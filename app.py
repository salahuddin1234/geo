import os
from flask import Flask, render_template, jsonify, request, send_file
from werkzeug.utils import secure_filename
import time
from pathlib import Path
import json

# Try to import geospatial libraries
GEOSPATIAL_AVAILABLE = False
try:
    import rasterio
    import geopandas as gpd
    import folium
    from PIL import Image
    import numpy as np
    import matplotlib
    matplotlib.use('Agg')  # Use non-interactive backend
    import matplotlib.pyplot as plt
    GEOSPATIAL_AVAILABLE = True
    print("All geospatial libraries available!")
except ImportError as e:
    print(f"Warning: Some geospatial libraries not available: {e}")
    GEOSPATIAL_AVAILABLE = False

app = Flask(__name__)
# Configure the upload folder for KML files
UPLOAD_FOLDER = 'uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Allowed file extensions
ALLOWED_EXTENSIONS = {'kml', 'kmz', 'tif', 'tiff', 'cog', 'shp', 'geojson', 'json'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    """Serves the main HTML page."""
    return render_template('index.html')

@app.route('/test')
def test():
    """Serves the simple test page."""
    return send_file('simple_test.html')

@app.route('/fixed')
def fixed():
    """Serves the fixed version of the main page."""
    return send_file('templates/index_fixed.html')

@app.route('/upload_kml', methods=['POST'])
def upload_kml():
    """Handles KML file uploads."""
    if 'file' not in request.files:
        return jsonify({'success': False, 'message': 'No file part'}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({'success': False, 'message': 'No selected file'}), 400

    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        return jsonify({'success': True, 'message': f'File {filename} uploaded successfully'}), 200
    else:
        return jsonify({'success': False, 'message': 'Invalid file type'}), 400

@app.route('/list_files')
def list_files():
    """Lists all files in the uploads folder and subfolders with archive categorization."""
    files = []
    upload_path = Path(app.config['UPLOAD_FOLDER'])
    
    if upload_path.exists():
        # Scan all files in uploads folder and subfolders
        for file_path in upload_path.rglob('*'):
            if file_path.is_file():
                # Get relative path from uploads folder
                relative_path = file_path.relative_to(upload_path)
                
                # Extract archive info from folder structure and filename
                archive_info = extract_archive_info_from_path(relative_path)
                
                file_info = {
                    'name': file_path.name,
                    'path': str(relative_path).replace('\\', '/'),
                    'size': file_path.stat().st_size,
                    'type': file_path.suffix.lower()[1:] if file_path.suffix else 'unknown',
                    'archive': archive_info['archive'],
                    'location': archive_info['location'],
                    'date': archive_info['date'],
                    'folder': archive_info['folder']
                }
                files.append(file_info)
    
    return jsonify(files)

def extract_archive_info_from_path(relative_path):
    """Extract archive, location, and date information from file path and filename."""
    # Default values
    archive = "General"
    location = "Unknown"
    date = "Unknown"
    folder = "uploads"
    
    # Get folder structure
    path_parts = relative_path.parts
    if len(path_parts) > 1:
        folder = path_parts[0]  # First folder name
        archive = f"{folder.title()} Archive"
        location = folder.title()
    
    filename = relative_path.name
    
    # Check for specific patterns in folder names
    folder_lower = folder.lower()
    if "chang" in folder_lower or "guan" in folder_lower or "psh" in folder_lower:
        archive = "Chang Guan Archive"
        location = "Chang Guan"
    elif "skysat" in folder_lower or "sky" in folder_lower:
        archive = "Skysat Archive"
        location = "Skysat"
    elif "planet" in folder_lower:
        archive = "Planet Archive"
        location = "Planet"
    elif "sentinel" in folder_lower:
        archive = "Sentinel Archive"
        location = "Sentinel"
    
    # Try to extract date from filename
    import re
    date_match = re.search(r'(\d{8})', filename)  # Look for 8-digit date
    if date_match:
        date_str = date_match.group(1)
        try:
            # Convert YYYYMMDD to readable format
            date = f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:8]}"
        except:
            date = date_str
    
    return {
        'archive': archive,
        'location': location,
        'date': date,
        'folder': folder
    }

@app.route('/display_raster/<path:filepath>')
def display_raster(filepath):
    """Displays raster files (GeoTIFF, COG) as interactive map with streaming tiles."""
    if not GEOSPATIAL_AVAILABLE:
        return jsonify({'error': 'Geospatial libraries not available'}), 500
    
    try:
        # Construct full path from uploads folder, handling both forward and backward slashes
        filepath_normalized = filepath.replace('/', os.sep).replace('\\', os.sep)
        full_filepath = os.path.join(app.config['UPLOAD_FOLDER'], filepath_normalized)
        print(f"Display raster - Original filepath: {filepath}")
        print(f"Display raster - Normalized filepath: {filepath_normalized}")
        print(f"Display raster - Full filepath: {full_filepath}")
        print(f"Display raster - File exists: {os.path.exists(full_filepath)}")
        
        # Use a simple static image approach to avoid Flask context issues
        try:
            import rasterio
            from PIL import Image
            import numpy as np
            import io
            
            with rasterio.open(full_filepath) as src:
                # Read the raster data
                data = src.read()
                
                # Handle different band configurations
                if data.shape[0] == 1:
                    # Single band - convert to grayscale
                    band_data = data[0]
                    # Normalize to 0-255
                    band_data = ((band_data - band_data.min()) / (band_data.max() - band_data.min()) * 255).astype(np.uint8)
                    img = Image.fromarray(band_data, mode='L')
                elif data.shape[0] == 3:
                    # RGB - use first 3 bands
                    rgb_data = data[:3]
                    # Normalize each band to 0-255
                    rgb_normalized = np.zeros((3, rgb_data.shape[1], rgb_data.shape[2]), dtype=np.uint8)
                    for i in range(3):
                        band = rgb_data[i]
                        if band.max() > band.min():
                            rgb_normalized[i] = ((band - band.min()) / (band.max() - band.min()) * 255).astype(np.uint8)
                        else:
                            rgb_normalized[i] = band.astype(np.uint8)
                    
                    # Convert to PIL Image
                    img = Image.fromarray(np.transpose(rgb_normalized, (1, 2, 0)), mode='RGB')
                else:
                    # Multiple bands - use first 3 for RGB
                    rgb_data = data[:3]
                    rgb_normalized = np.zeros((3, rgb_data.shape[1], rgb_data.shape[2]), dtype=np.uint8)
                    for i in range(3):
                        band = rgb_data[i]
                        if band.max() > band.min():
                            rgb_normalized[i] = ((band - band.min()) / (band.max() - band.min()) * 255).astype(np.uint8)
                        else:
                            rgb_normalized[i] = band.astype(np.uint8)
                    
                    img = Image.fromarray(np.transpose(rgb_normalized, (1, 2, 0)), mode='RGB')
                
                # Resize if too large
                max_size = 1024
                if img.width > max_size or img.height > max_size:
                    img.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
                
                # Convert to bytes
                img_buffer = io.BytesIO()
                img.save(img_buffer, format='PNG', optimize=True)
                img_buffer.seek(0)
                
                return send_file(img_buffer, mimetype='image/png')
                
        except Exception as e:
            print(f"Error processing raster: {e}")
            return jsonify({'error': f'Error processing raster: {str(e)}'}), 500
            
        except Exception as e:
            print(f"Error creating leafmap: {e}")
            # Fallback to static image if leafmap fails
            try:
                import rasterio
                from PIL import Image
                import numpy as np
                import io
                
                with rasterio.open(full_filepath) as src:
                    # Read the raster data
                    data = src.read()
                    
                    # Handle different band configurations
                    if data.shape[0] == 1:
                        # Single band - convert to grayscale
                        band_data = data[0]
                        # Normalize to 0-255
                        band_data = ((band_data - band_data.min()) / (band_data.max() - band_data.min()) * 255).astype(np.uint8)
                        img = Image.fromarray(band_data, mode='L')
                    elif data.shape[0] == 3:
                        # RGB - use first 3 bands
                        rgb_data = data[:3]
                        # Normalize each band to 0-255
                        rgb_normalized = np.zeros((3, rgb_data.shape[1], rgb_data.shape[2]), dtype=np.uint8)
                        for i in range(3):
                            band = rgb_data[i]
                            if band.max() > band.min():
                                rgb_normalized[i] = ((band - band.min()) / (band.max() - band.min()) * 255).astype(np.uint8)
                            else:
                                rgb_normalized[i] = band.astype(np.uint8)
                        
                        # Convert to PIL Image
                        img = Image.fromarray(np.transpose(rgb_normalized, (1, 2, 0)), mode='RGB')
                    else:
                        # Multiple bands - use first 3 for RGB
                        rgb_data = data[:3]
                        rgb_normalized = np.zeros((3, rgb_data.shape[1], rgb_data.shape[2]), dtype=np.uint8)
                        for i in range(3):
                            band = rgb_data[i]
                            if band.max() > band.min():
                                rgb_normalized[i] = ((band - band.min()) / (band.max() - band.min()) * 255).astype(np.uint8)
                            else:
                                rgb_normalized[i] = band.astype(np.uint8)
                        
                        img = Image.fromarray(np.transpose(rgb_normalized, (1, 2, 0)), mode='RGB')
                    
                    # Resize if too large
                    max_size = 1024
                    if img.width > max_size or img.height > max_size:
                        img.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
                    
                    # Convert to bytes
                    img_buffer = io.BytesIO()
                    img.save(img_buffer, format='PNG', optimize=True)
                    img_buffer.seek(0)
                    
                    return send_file(img_buffer, mimetype='image/png')
                    
            except Exception as e2:
                print(f"Error with fallback: {e2}")
                return jsonify({'error': f'Error processing raster: {str(e2)}'}), 500
        
    except Exception as e:
        print(f"Error displaying raster: {e}")
        return jsonify({'error': f'Error displaying raster: {str(e)}'}), 500

@app.route('/map_with_raster/<path:filepath>')
def map_with_raster(filepath):
    """Creates a leafmap with the raster layer already added."""
    if not GEOSPATIAL_AVAILABLE:
        return jsonify({'error': 'Geospatial libraries not available'}), 500
    
    try:
        # Construct full path from uploads folder, handling both forward and backward slashes
        filepath_normalized = filepath.replace('/', os.sep).replace('\\', os.sep)
        full_filepath = os.path.join(app.config['UPLOAD_FOLDER'], filepath_normalized)
        print(f"Map with raster - Original filepath: {filepath}")
        print(f"Map with raster - Normalized filepath: {filepath_normalized}")
        print(f"Map with raster - Full filepath: {full_filepath}")
        print(f"Map with raster - File exists: {os.path.exists(full_filepath)}")
        
        # Create leafmap with raster layer
        try:
            import leafmap.foliumap as leafmap
            import rasterio

            # Create a map with satellite basemap
            m = leafmap.Map(
                center=[0, 0],
                zoom=2,
                basemap="HYBRID",
                height=600,
                width=800
            )

            # Add multiple basemap options
            m.add_basemap("OpenStreetMap")
            m.add_basemap("HYBRID")
            m.add_basemap("SATELLITE")

            # Add the raster layer
            try:
                # Try to add as COG layer first (for cloud optimized geotiffs)
                m.add_cog_layer(
                    full_filepath,
                    name=os.path.basename(filepath),
                    opacity=1.0,
                    zoom_to_layer=True
                )
                print(f"Added COG layer: {filepath}")
            except Exception as cog_error:
                print(f"COG layer failed, trying regular raster: {cog_error}")
                # Fallback to regular raster layer
                m.add_raster(
                    full_filepath,
                    layer_name=os.path.basename(filepath),
                    zoom_to_layer=True
                )
                print(f"Added regular raster layer: {filepath}")

            # Get the HTML content
            map_html = m._repr_html_()
            print(f"Map with raster HTML generated, length: {len(map_html)}")

            return map_html

        except Exception as e:
            print(f"Error creating map with raster: {e}")
            return jsonify({'error': f'Error creating map with raster: {str(e)}'}), 500
        
    except Exception as e:
        print(f"Error creating map with raster: {e}")
        return jsonify({'error': f'Error creating map with raster: {str(e)}'}), 500

@app.route('/get_raster_tile/<filename>/<int:z>/<int:x>/<int:y>')
def get_raster_tile(filename, z, x, y):
    """Serves raster tiles for COG streaming."""
    if not GEOSPATIAL_AVAILABLE:
        return jsonify({'error': 'Geospatial libraries not available'}), 500
    
    try:
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        
        import rasterio
        from rasterio.warp import transform_bounds
        import mercantile
        
        # Calculate tile bounds
        tile_bounds = mercantile.bounds(x, y, z)
        
        with rasterio.open(filepath) as src:
            # Read the tile data
            window = src.window(*tile_bounds)
            data = src.read(window=window)
            
            # Convert to image
            if data.shape[0] >= 3:
                # RGB
                rgb = np.stack([data[0], data[1], data[2]], axis=2)
                if rgb.max() > 255:
                    rgb = (rgb / rgb.max() * 255).astype(np.uint8)
                img = Image.fromarray(rgb)
            else:
                # Grayscale
                if data[0].max() > 255:
                    data[0] = (data[0] / data[0].max() * 255).astype(np.uint8)
                img = Image.fromarray(data[0], mode='L')
            
            # Save tile
            import io
            img_buffer = io.BytesIO()
            img.save(img_buffer, format='PNG')
            img_buffer.seek(0)
            
            return send_file(img_buffer, mimetype='image/png')
            
    except Exception as e:
        print(f"Error serving tile: {e}")
        return jsonify({'error': f'Error serving tile: {str(e)}'}), 500

@app.route('/display_vector/<path:filepath>')
def display_vector(filepath):
    """Displays vector files (KML, Shapefile, GeoJSON) as images."""
    if not GEOSPATIAL_AVAILABLE:
        return jsonify({'error': 'Geospatial libraries not available'}), 500
    
    try:
        # Construct full path from uploads folder, handling both forward and backward slashes
        filepath_normalized = filepath.replace('/', os.sep).replace('\\', os.sep)
        full_filepath = os.path.join(app.config['UPLOAD_FOLDER'], filepath_normalized)
        
        # Read vector data
        gdf = gpd.read_file(full_filepath)
        
        # Create a figure
        fig, ax = plt.subplots(1, 1, figsize=(12, 8))
        gdf.plot(ax=ax)
        plt.title(f'Vector: {filename}')
        plt.axis('off')
        
        # Save to bytes
        import io
        img_buffer = io.BytesIO()
        plt.savefig(img_buffer, format='png', bbox_inches='tight', dpi=150)
        img_buffer.seek(0)
        plt.close()
        
        return send_file(img_buffer, mimetype='image/png')
        
    except Exception as e:
        print(f"Error displaying vector: {e}")
        return jsonify({'error': f'Error displaying vector: {str(e)}'}), 500

@app.route('/get_file_info/<path:filepath>')
def get_file_info(filepath):
    """Gets detailed information about a geospatial file."""
    # Construct full path from uploads folder, handling both forward and backward slashes
    filepath_normalized = filepath.replace('/', os.sep).replace('\\', os.sep)
    full_filepath = os.path.join(app.config['UPLOAD_FOLDER'], filepath_normalized)
    
    if not os.path.exists(full_filepath):
        return jsonify({'error': 'File not found'}), 404
    
    file_info = {
        'name': Path(filepath).name,
        'path': filepath,
        'size': os.path.getsize(full_filepath),
        'type': Path(filepath).suffix.lower()[1:] if Path(filepath).suffix else 'unknown'
    }
    
    if not GEOSPATIAL_AVAILABLE:
        file_info['note'] = 'Geospatial libraries not available for detailed metadata'
        return jsonify(file_info)
    
    try:
        file_ext = Path(filename).suffix.lower()
        
        if file_ext in ['.tif', '.tiff', '.cog']:
            # Raster file
            with rasterio.open(full_filepath) as src:
                file_info.update({
                    'width': src.width,
                    'height': src.height,
                    'bands': src.count,
                    'crs': str(src.crs),
                    'bounds': list(src.bounds),
                    'dtype': str(src.dtypes[0])
                })
        elif file_ext in ['.kml', '.kmz', '.shp', '.geojson', '.json']:
            # Vector file
            gdf = gpd.read_file(full_filepath)
            file_info.update({
                'features': len(gdf),
                'columns': list(gdf.columns),
                'crs': str(gdf.crs),
                'bounds': list(gdf.total_bounds) if not gdf.empty else None
            })
            
    except Exception as e:
        file_info['error'] = f'Error reading file metadata: {str(e)}'
    
    return jsonify(file_info)

@app.route('/run_algo', methods=['POST'])
def run_algorithm():
    """
    Placeholder endpoint to run a Python algorithm.
    This is where you would load and process your COG file.
    """
    data = request.json
    algorithm_name = data.get('algorithm_name')
    # You can also pass other parameters from the frontend
    # For example, the KML file path or date range

    if not algorithm_name:
        return jsonify({'success': False, 'message': 'Algorithm name not provided'}), 400

    print(f"Running algorithm: {algorithm_name}")

    # --- Your Python Algorithm Logic Here ---
    # Example using rasterio (uncomment and modify as needed)
    # try:
    #     with rasterio.open('path/to/your/cog.tif') as src:
    #         # Example: Read the raster data
    #         raster_data = src.read(1)
    #
    #         # Example: Perform some processing
    #         processed_data = some_processing_function(raster_data)
    #
    #         # Respond to the frontend
    #         return jsonify({
    #             'success': True,
    #             'message': f'{algorithm_name} completed.',
    #             'result': processed_data.tolist() # Convert to a list to send as JSON
    #         })
    # except Exception as e:
    #     print(f"Error processing COG file: {e}")
    #     return jsonify({'success': False, 'message': 'An error occurred during processing'}), 500
    # ----------------------------------------

    # For now, we will simulate a processing delay.
    time.sleep(3) # Simulate a 3-second processing time

    return jsonify({'success': True, 'message': f'Algorithm "{algorithm_name}" finished successfully'})

@app.route('/test_image')
def test_image():
    """Serves a simple test image to verify frontend display."""
    try:
        from PIL import Image, ImageDraw
        
        # Create a simple test image
        img = Image.new('RGB', (400, 300), color='blue')
        draw = ImageDraw.Draw(img)
        draw.text((50, 50), "Test Image", fill='white')
        draw.text((50, 100), "If you can see this,", fill='white')
        draw.text((50, 150), "the display is working!", fill='white')
        
        # Save to bytes
        import io
        img_buffer = io.BytesIO()
        img.save(img_buffer, format='PNG')
        img_buffer.seek(0)
        
        return send_file(img_buffer, mimetype='image/png')
        
    except Exception as e:
        print(f"Error creating test image: {e}")
        return jsonify({'error': f'Error creating test image: {str(e)}'}), 500

@app.route('/test_map')
def test_map():
    """Serves a simple test map to verify leafmap is working."""
    try:
        import leafmap.foliumap as leafmap
        
        # Create a simple map
        m = leafmap.Map(
            center=[0, 0],
            zoom=2,
            basemap="OpenStreetMap",
            height=600,
            width=800
        )
        
        # Add a simple marker
        m.add_marker([0, 0], popup="Test Marker")
        
        # Get the HTML content
        map_html = m._repr_html_()
        print(f"Test map HTML generated, length: {len(map_html)}")
        
        return map_html
    except Exception as e:
        print(f"Error creating test map: {e}")
        return jsonify({'error': f'Error creating test map: {str(e)}'}), 500

@app.route('/default_map')
def default_map():
    """Serves the default leafmap basemap that loads when the site opens."""
    try:
        import leafmap.foliumap as leafmap
        
        # Create a map with satellite basemap
        m = leafmap.Map(
            center=[0, 0],
            zoom=2,
            basemap="HYBRID",  # Satellite + labels
            height=600,
            width=800
        )
        
        # Add multiple basemap options
        m.add_basemap("OpenStreetMap")
        m.add_basemap("HYBRID")
        m.add_basemap("SATELLITE")
        
        # Add a welcome message
        m.add_marker([0, 0], popup="Welcome to Satellite Imagery Viewer<br>Select a file from the archive to view")
        
        # Get the HTML content
        map_html = m._repr_html_()
        print(f"Default map HTML generated, length: {len(map_html)}")
        
        return map_html
    except Exception as e:
        print(f"Error creating default map: {e}")
        # Fallback to simple HTML if leafmap fails
        return f"""
        <html>
        <head>
            <title>Satellite Imagery Viewer</title>
            <style>
                body {{ margin: 0; padding: 0; background: #1a1a1a; color: white; font-family: Arial, sans-serif; }}
                .container {{ display: flex; align-items: center; justify-content: center; height: 100vh; text-align: center; }}
                .message {{ background: rgba(0,0,0,0.8); padding: 20px; border-radius: 10px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="message">
                    <h2>Satellite Imagery Viewer</h2>
                    <p>Select a file from the archive to view</p>
                    <p style="color: #ef4444;">Map loading error: {str(e)}</p>
                </div>
            </div>
        </body>
        </html>
        """

if __name__ == '__main__':
    app.run(debug=True)
