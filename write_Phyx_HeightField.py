# reader by seberoth (https://gist.github.com/seberoth/3e195360fec06281f5f78d4306751276) 

import base64
import json
import struct

# import bpy


def load_json(filename):
    with open(filename) as json_file:
        data = json.load(json_file)
    return data


class BinaryWriter:
    def __init__(self):
        self._buffer = bytearray()

    @property
    def buffer(self):
        return bytes(self._buffer)

    def _write_internal(self, data: bytes):
        self._buffer.extend(data)

    def write_byte(self, value):
        self._write_internal(struct.pack("B", int(value)))

    def write_chars(self, data: bytes):
        self._write_internal(struct.pack(f"{len(data)}s", data))

    def write_int16(self, value):
        self._write_internal(struct.pack("h", int(value)))

    def write_uint16(self, value):
        self._write_internal(struct.pack("H", int(value)))

    def write_uint32(self, value):
        self._write_internal(struct.pack("I", int(value)))

    def write_single(self, value):
        self._write_internal(struct.pack("f", float(value)))


class BinaryReader:
    __position = 0
    __length = 0

    def __init__(self, buffer):
        self.__buffer = buffer
        self.__length = len(buffer)

    @property
    def position(self):
        return self.__position

    @position.setter
    def position(self, value):
        self.__position = value

    @property
    def length(self):
        return self.__length

    def __read_internal(self, count):
        data = self.__buffer[self.position : self.position + count]
        self.position += count
        return data

    def read_byte(self):
        return struct.unpack("B", self.__read_internal(1))[0]

    def read_chars(self, count):
        return struct.unpack(f"{count}s", self.__read_internal(count))[0]

    def read_int16(self):
        return struct.unpack("h", self.__read_internal(2))[0]

    def read_uint16(self):
        return struct.unpack("H", self.__read_internal(2))[0]

    def read_uint32(self):
        return struct.unpack("I", self.__read_internal(4))[0]

    def read_single(self):
        return struct.unpack("f", self.__read_internal(4))[0]


class PhysXReader:
    @staticmethod
    def __read_header(br):
        return {
            "type1": br.read_chars(3),
            "mismatch": (br.read_byte() & 1) != 1,
            "type2": br.read_chars(4),
            "version": br.read_uint32(),
        }

    @staticmethod
    def __load_heightfield(br, header):
        result = {
            "rows": br.read_uint32(),
            "columns": br.read_uint32(),
        }

        if header["version"] >= 2:
            result["row_limit"] = br.read_uint32()
            result["col_limit"] = br.read_uint32()
            result["nb_columns"] = br.read_uint32()
        else:
            result["row_limit"] = br.read_single()
            result["col_limit"] = br.read_single()
            result["nb_columns"] = br.read_single()

        result["thickness"] = br.read_single()
        result["convex_edge_threshold"] = br.read_single()
        result["flags"] = br.read_uint16()
        result["format"] = br.read_uint32()

        result["min_max_bounds"] = {
            "min": {"x": 0, "y": 0, "z": 0},
            "max": {"x": 0, "y": 0, "z": 0},
        }
        result["min_max_bounds"]["min"]["x"] = br.read_single()
        result["min_max_bounds"]["min"]["y"] = br.read_single()
        result["min_max_bounds"]["min"]["z"] = br.read_single()
        result["min_max_bounds"]["max"]["x"] = br.read_single()
        result["min_max_bounds"]["max"]["y"] = br.read_single()
        result["min_max_bounds"]["max"]["z"] = br.read_single()

        result["sample_stride"] = br.read_uint32()
        result["nb_samples"] = br.read_uint32()
        result["min_height"] = br.read_single()
        result["max_height"] = br.read_single()

        result["samples"] = []

        nb_verts = result["rows"] * result["columns"]
        if nb_verts > 0:
            for _ in range(nb_verts):
                result["samples"].append(
                    {
                        "height": br.read_int16(),
                        "material_index_0": br.read_byte(),
                        "material_index_1": br.read_byte(),
                    }
                )

        return result

    @staticmethod
    def load(b64str):
        data = base64.b64decode(b64str)
        br = BinaryReader(data)

        result = []

        while br.position < br.length:
            header = PhysXReader.__read_header(br)

            if header["type1"] == b"NXS" and header["type2"] == b"HFHF":
                result.append(PhysXReader.__load_heightfield(br, header))
            else:
                raise Exception("Unsupported PhysX stream type")

        return result


class PhysX:
    @staticmethod
    def __write_header(bw: BinaryWriter, version: int = 2):
        # type1: "NXS"
        bw.write_chars(b"NXS")

        # mismatch flag byte: reader interprets mismatch = (byte & 1) != 1
        # Use 1 so that mismatch becomes False when reading.
        bw.write_byte(1)

        # type2: "HFHF"
        bw.write_chars(b"HFHF")

        # version
        bw.write_uint32(version)

    @staticmethod
    def __write_heightfield(bw: BinaryWriter, hf: dict, version: int = 2):
        rows = int(hf["rows"])
        cols = int(hf["columns"])

        bw.write_uint32(rows)
        bw.write_uint32(cols)

        if version >= 2:
            bw.write_uint32(int(hf["row_limit"]))
            bw.write_uint32(int(hf["col_limit"]))
            bw.write_uint32(int(hf["nb_columns"]))
        else:
            bw.write_single(float(hf["row_limit"]))
            bw.write_single(float(hf["col_limit"]))
            bw.write_single(float(hf["nb_columns"]))

        bw.write_single(float(hf["thickness"]))
        bw.write_single(float(hf["convex_edge_threshold"]))
        bw.write_uint16(int(hf["flags"]))
        bw.write_uint32(int(hf["format"]))

        bounds = hf["min_max_bounds"]
        mn = bounds["min"]
        mx = bounds["max"]

        bw.write_single(float(mn["x"]))
        bw.write_single(float(mn["y"]))
        bw.write_single(float(mn["z"]))
        bw.write_single(float(mx["x"]))
        bw.write_single(float(mx["y"]))
        bw.write_single(float(mx["z"]))

        # Sample metadata / statistics
        samples = hf["samples"]
        nb_samples = len(samples)
        bw.write_uint32(int(hf.get("sample_stride", 4)))
        bw.write_uint32(nb_samples)
        bw.write_single(float(hf["min_height"]))
        bw.write_single(float(hf["max_height"]))

        # Heightfield samples
        for s in samples:
            bw.write_int16(int(s["height"]))
            bw.write_byte(int(s["material_index_0"]))
            bw.write_byte(int(s["material_index_1"]))

    @staticmethod
    def save(heightfields):
        """Serializes one or more heightfield dicts to a base64 string.

        The input should be the same structure returned by read_Phyx_HeightField.PhysX.load().
        """
        if not isinstance(heightfields, (list, tuple)):
            heightfields = [heightfields]

        bw = BinaryWriter()

        for hf in heightfields:
            PhysX.__write_header(bw, version=int(hf.get("version", 2)))
            PhysX.__write_heightfield(bw, hf, version=int(hf.get("version", 2)))

        raw_bytes = bw.buffer
        return base64.b64encode(raw_bytes).decode("ascii")

def main():
    # Example: export a 72x72 grid from the active Blender mesh object using
    # the original heightfield in the sector JSON as a template, so that
    # header/metadata fields match what the game expects. Adjust paths and
    # rows/cols/height_scale as needed for your mesh.

    """
    sector_json_path = (
        r"F:\dev0\prjk\Wolvenkit Projects\Hitogashima\source\raw\base\worlds\03_night_city\_compiled\default\exterior_-13_11_0_3.streamingsector.json"
    )

    export_heightfield_with_template_from_active_object(
        rows=72,
        cols=72,
        sector_json_path=sector_json_path,
        out_path=r"F:\dev0\prjk\Wolvenkit Projects\Hitogashima\source\raw\base\worlds\03_night_city\_compiled\default\heightfield_from_geo.txt",
        height_scale=0.001,
    )
    """

    validHFbase64 = ""

    with open(r"F:\dev0\prjk\Wolvenkit Projects\Hitogashima\source\raw\base\worlds\03_night_city\_compiled\default\heightfield_copied.txt", "r", encoding="utf-8") as file:
        validHFbase64 = file.read()

    validHF = PhysXReader.load(validHFbase64)
    print("loaded hf from string")

    reencodedHFbase64 = PhysX.save(validHF)
    print("re-encoded hf to string")

    roundTripValid = validHFbase64 == reencodedHFbase64
    print(f"round trip valid: {roundTripValid}")

    folderStub = r"F:\dev0\prjk\Wolvenkit Projects\Hitogashima\source\raw\base\worlds\03_night_city\_compiled\default"
    with open(folderStub + r"\heightfield_roundtrip_in.txt", "w", encoding="utf-8") as file:
        file.write(reencodedHFbase64)

if __name__ == "__main__":
    main()

