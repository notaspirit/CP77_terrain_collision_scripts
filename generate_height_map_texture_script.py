import bpy
import bmesh
from mathutils import Vector
import numpy as np

def generate_heightmap(resolution=1024, output_path="/tmp/heightmap.png"):
    """
    Generate a greyscale height map from the currently selected mesh
    
    Args:
        resolution: Output image resolution (width and height)
        output_path: Where to save the height map image
    """
    
    # Get the active object
    obj = bpy.context.active_object
    
    if obj is None or obj.type != 'MESH':
        print("Error: No mesh object selected")
        return
    
    # Create a bmesh from the object
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.transform(obj.matrix_world)
    
    # Get all vertex positions
    verts = [v.co for v in bm.verts]
    
    if len(verts) == 0:
        print("Error: Mesh has no vertices")
        bm.free()
        return
    
    # Find bounds
    min_x = min(v.x for v in verts)
    max_x = max(v.x for v in verts)
    min_y = min(v.y for v in verts)
    max_y = max(v.y for v in verts)
    min_z = min(v.z for v in verts)
    max_z = max(v.z for v in verts)
    
    print(f"Mesh bounds: X({min_x:.2f}, {max_x:.2f}) Y({min_y:.2f}, {max_y:.2f}) Z({min_z:.2f}, {max_z:.2f})")
    
    # Create image
    if "HeightMap" in bpy.data.images:
        img = bpy.data.images["HeightMap"]
        img.scale(resolution, resolution)
    else:
        img = bpy.data.images.new("HeightMap", resolution, resolution)
    
    # Initialize image with black
    pixels = np.zeros(resolution * resolution * 4)
    
    # For each pixel, cast a ray downward and find the highest intersection
    for py in range(resolution):
        for px in range(resolution):
            # Convert pixel coordinates to world coordinates
            u = px / resolution
            v = py / resolution
            
            world_x = min_x + u * (max_x - min_x)
            world_y = min_y + v * (max_y - min_y)
            
            # Cast ray from top to bottom
            ray_origin = Vector((world_x, world_y, max_z + 1.0))
            ray_direction = Vector((0, 0, -1))
            
            # Find intersection with mesh
            result, location, normal, index = obj.ray_cast(ray_origin, ray_direction)
            
            if result:
                # Normalize height to 0-1 range
                height = (location.z - min_z) / (max_z - min_z) if max_z != min_z else 0.5
                
                # Set pixel value (RGBA)
                idx = (py * resolution + px) * 4
                pixels[idx] = height      # R
                pixels[idx + 1] = height  # G
                pixels[idx + 2] = height  # B
                pixels[idx + 3] = 1.0     # A
    
    # Apply pixels to image
    img.pixels = pixels.tolist()
    img.filepath_raw = output_path
    img.file_format = 'PNG'
    img.save()
    
    bm.free()
    
    print(f"Height map generated successfully: {output_path}")
    print(f"Resolution: {resolution}x{resolution}")

# Run the function
generate_heightmap(resolution=72, output_path="F:\dev0\prjk\Hitogashima\heightmap_low.png")