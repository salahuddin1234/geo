# Flask GeoAI Application

A Flask web application for displaying and processing geospatial data using the GeoAI library.

## Features

- Upload and display KML files
- Display raster data (GeoTIFF, COG) using GeoAI
- Display vector data (KML, Shapefile, GeoJSON) using GeoAI
- Interactive sidebar with file management
- Collapsible UI with dynamic image sizing
- Algorithm execution endpoints for geospatial processing

## Installation

### Prerequisites

1. **Conda Environment**: Make sure you have a conda environment named "geo" set up
2. **GDAL**: Install GDAL on your system first (required for rasterio and geopandas)

### Install Dependencies

```bash
# Activate your conda environment
conda activate geo

# Install the required packages
pip install -r requirements.txt
```

### Manual Installation (if pip install fails)

```bash
# Install core packages
pip install Flask==2.3.3 Werkzeug==2.3.7

# Install geospatial packages
conda install -c conda-forge rasterio geopandas folium matplotlib pillow numpy

# Install GeoAI
pip install geoai
```

## Usage

### Running the Application

```bash
# Make sure you're in the conda environment
conda activate geo

# Run the Flask application
python app.py
```

The application will be available at `http://localhost:5000`

### File Structure

```
flask/
├── app.py                 # Main Flask application
├── requirements.txt       # Python dependencies
├── uploads/              # Uploaded files directory
│   └── *.tif            # Your raster files
└── templates/
    └── index.html        # Web interface
```

### Supported File Types

- **Raster**: `.tif`, `.tiff`, `.cog` (Cloud Optimized GeoTIFF)
- **Vector**: `.kml`, `.shp`, `.geojson`

### Features

1. **File Upload**: Upload KML files through the web interface
2. **File Display**: View raster and vector data in the main imagery area
3. **File Management**: Browse uploaded files in the sidebar
4. **Dynamic UI**: Collapsible sidebar with responsive design
5. **Algorithm Execution**: Run geospatial algorithms (placeholder endpoints)

## API Endpoints

- `GET /` - Main web interface
- `POST /upload_kml` - Upload KML files
- `GET /list_files` - List all files in uploads folder
- `GET /display_raster/<filename>` - Display raster data as image
- `GET /display_vector/<filename>` - Display vector data as image
- `GET /get_file_info/<filename>` - Get file metadata
- `POST /run_algo` - Execute geospatial algorithms

## Troubleshooting

### Common Issues

1. **GDAL not found**: Install GDAL first using conda:
   ```bash
   conda install -c conda-forge gdal
   ```

2. **Import errors**: Make sure all packages are installed in the correct conda environment:
   ```bash
   conda activate geo
   pip list | grep -E "(geoai|rasterio|geopandas)"
   ```

3. **File display issues**: Check that files are in the correct format and the uploads directory exists.

### Development

To modify the application:

1. Edit `app.py` for backend changes
2. Edit `templates/index.html` for frontend changes
3. Add new dependencies to `requirements.txt`

## License

This project is for educational and development purposes. 


Used the direct path: I ran the Flask app using the conda environment's Python directly: C:\ProgramData\Anaconda3\envs\geo\python.exe app.py