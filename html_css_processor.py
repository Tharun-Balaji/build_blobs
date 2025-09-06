#!/usr/bin/env python3
"""
HTML/CSS to Base64 JSON Processor

This script processes HTML and CSS files, minifies them, encodes them to base64,
and outputs JSON files containing the encoded content.

Author: Claude
Version: 1.0
Compatible with: Windows, Linux, macOS
"""

import os
import sys
import json
import base64
import logging
import argparse
from pathlib import Path
from typing import List, Optional, Dict, Tuple
import traceback

# External libraries for minification (install with: pip install htmlmin csscompressor)
try:
    import htmlmin
    HTMLMIN_AVAILABLE = True
except ImportError:
    HTMLMIN_AVAILABLE = False

try:
    import csscompressor
    CSSCOMPRESSOR_AVAILABLE = True
except ImportError:
    try:
        # Fallback to cssmin if csscompressor is not available
        import cssmin
        CSSMIN_AVAILABLE = True
        CSSCOMPRESSOR_AVAILABLE = False
    except ImportError:
        CSSMIN_AVAILABLE = False
        CSSCOMPRESSOR_AVAILABLE = False


class HTMLCSSProcessor:
    """
    A processor class that handles the conversion of HTML and CSS files
    into base64-encoded JSON objects.
    """
    
    def __init__(self, source_dir: str, target_dir: str, log_level: str = 'INFO'):
        """
        Initialize the processor with source and target directories.
        
        Args:
            source_dir (str): Path to source directory containing HTML/CSS files
            target_dir (str): Path to target directory for output JSON files
            log_level (str): Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        """
        self.source_dir = Path(source_dir).resolve()
        self.target_dir = Path(target_dir).resolve()
        
        # Setup logging
        self.setup_logging(log_level)
        
        # Statistics tracking
        self.stats = {
            'processed': 0,
            'skipped': 0,
            'errors': 0,
            'total_files': 0
        }
        
        self.logger.info("HTMLCSSProcessor initialized")
        self.logger.info(f"Source directory: {self.source_dir}")
        self.logger.info(f"Target directory: {self.target_dir}")
        
    def setup_logging(self, log_level: str = 'INFO'):
        """
        Setup comprehensive logging configuration.
        
        Args:
            log_level (str): Logging level
        """
        # Create logs directory if it doesn't exist
        log_dir = Path('logs')
        log_dir.mkdir(exist_ok=True)
        
        # Configure logging
        log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        
        # Setup logger
        self.logger = logging.getLogger('HTMLCSSProcessor')
        self.logger.setLevel(getattr(logging, log_level.upper()))
        
        # Clear existing handlers
        self.logger.handlers.clear()
        
        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(getattr(logging, log_level.upper()))
        console_formatter = logging.Formatter(log_format)
        console_handler.setFormatter(console_formatter)
        self.logger.addHandler(console_handler)
        
        # File handler
        file_handler = logging.FileHandler(
            log_dir / 'html_css_processor.log',
            mode='a',
            encoding='utf-8'
        )
        file_handler.setLevel(logging.DEBUG)
        file_formatter = logging.Formatter(log_format)
        file_handler.setFormatter(file_formatter)
        self.logger.addHandler(file_handler)
        
        self.logger.info("Logging system initialized")
        
    def validate_dependencies(self) -> bool:
        """
        Validate that required external libraries are available.
        
        Returns:
            bool: True if all dependencies are available, False otherwise
        """
        self.logger.info("Validating dependencies...")
        
        dependencies_ok = True
        
        if not HTMLMIN_AVAILABLE:
            self.logger.warning("htmlmin library not available. HTML minification will be skipped.")
            self.logger.warning("Install with: pip install htmlmin")
            dependencies_ok = False
            
        if not CSSCOMPRESSOR_AVAILABLE and not CSSMIN_AVAILABLE:
            self.logger.warning("CSS minification library not available. CSS minification will be skipped.")
            self.logger.warning("Install with: pip install csscompressor or pip install cssmin")
            dependencies_ok = False
            
        if dependencies_ok:
            self.logger.info("All dependencies are available")
        else:
            self.logger.warning("Some dependencies are missing. Processing will continue with limited functionality.")
            
        return dependencies_ok
        
    def validate_inputs(self) -> bool:
        """
        Validate input parameters and directories.
        
        Returns:
            bool: True if inputs are valid, False otherwise
        """
        self.logger.info("Validating input parameters...")
        
        # Check if source directory exists
        if not self.source_dir.exists():
            self.logger.error(f"Source directory does not exist: {self.source_dir}")
            return False
            
        if not self.source_dir.is_dir():
            self.logger.error(f"Source path is not a directory: {self.source_dir}")
            return False
            
        # Create target directory if it doesn't exist
        try:
            self.target_dir.mkdir(parents=True, exist_ok=True)
            self.logger.info(f"Target directory ready: {self.target_dir}")
        except Exception as e:
            self.logger.error(f"Failed to create target directory {self.target_dir}: {e}")
            return False
            
        self.logger.info("Input validation completed successfully")
        return True
        
    def get_html_files(self, filenames: Optional[List[str]] = None) -> List[Path]:
        """
        Get list of HTML files to process.
        
        Args:
            filenames (Optional[List[str]]): Specific filenames to process
            
        Returns:
            List[Path]: List of HTML file paths to process
        """
        self.logger.info("Gathering HTML files to process...")
        
        html_files = []
        
        if filenames:
            # Process specific files
            self.logger.info(f"Processing specific files: {filenames}")
            for filename in filenames:
                # Handle both with and without .html extension
                if not filename.endswith(('.html', '.htm')):
                    filename += '.html'
                    
                file_path = self.source_dir / filename
                if file_path.exists() and file_path.is_file():
                    html_files.append(file_path)
                    self.logger.debug(f"Added file: {file_path}")
                else:
                    self.logger.warning(f"File not found: {file_path}")
        else:
            # Process all HTML files in directory
            self.logger.info("Processing all HTML files in directory")
            for pattern in ['*.html', '*.htm']:
                found_files = list(self.source_dir.glob(pattern))
                html_files.extend(found_files)
                self.logger.debug(f"Found {len(found_files)} files with pattern {pattern}")
                
        self.logger.info(f"Total HTML files to process: {len(html_files)}")
        return html_files
        
    def minify_html(self, html_content: str) -> str:
        """
        Minify HTML content using htmlmin library.
        
        Args:
            html_content (str): Raw HTML content
            
        Returns:
            str: Minified HTML content
        """
        if not HTMLMIN_AVAILABLE:
            self.logger.warning("HTML minification skipped - htmlmin not available")
            return html_content
            
        try:
            minified = htmlmin.minify(
                html_content,
                remove_comments=True,
                remove_empty_space=True,
                remove_all_empty_space=False,
                reduce_empty_attributes=True,
                reduce_boolean_attributes=True,
                remove_optional_attribute_quotes=False,
                convert_charrefs=True,
                keep_pre=True
            )
            
            original_size = len(html_content)
            minified_size = len(minified)
            reduction = ((original_size - minified_size) / original_size) * 100
            
            self.logger.debug(f"HTML minified: {original_size} -> {minified_size} bytes "
                            f"({reduction:.1f}% reduction)")
            
            return minified
            
        except Exception as e:
            self.logger.error(f"HTML minification failed: {e}")
            self.logger.debug(f"Minification error traceback: {traceback.format_exc()}")
            return html_content
            
    def minify_css(self, css_content: str) -> str:
        """
        Minify CSS content using csscompressor or cssmin library.
        
        Args:
            css_content (str): Raw CSS content
            
        Returns:
            str: Minified CSS content
        """
        if CSSCOMPRESSOR_AVAILABLE:
            try:
                minified = csscompressor.compress(css_content)
                
                original_size = len(css_content)
                minified_size = len(minified)
                reduction = ((original_size - minified_size) / original_size) * 100
                
                self.logger.debug(f"CSS minified with csscompressor: {original_size} -> {minified_size} bytes "
                                f"({reduction:.1f}% reduction)")
                
                return minified
                
            except Exception as e:
                self.logger.error(f"CSS minification with csscompressor failed: {e}")
                self.logger.debug(f"CSS minification error traceback: {traceback.format_exc()}")
                
        elif CSSMIN_AVAILABLE:
            try:
                minified = cssmin.cssmin(css_content)
                
                original_size = len(css_content)
                minified_size = len(minified)
                reduction = ((original_size - minified_size) / original_size) * 100
                
                self.logger.debug(f"CSS minified with cssmin: {original_size} -> {minified_size} bytes "
                                f"({reduction:.1f}% reduction)")
                
                return minified
                
            except Exception as e:
                self.logger.error(f"CSS minification with cssmin failed: {e}")
                self.logger.debug(f"CSS minification error traceback: {traceback.format_exc()}")
                
        else:
            self.logger.warning("CSS minification skipped - no CSS minifier available")
            
        return css_content
        
    def encode_to_base64(self, content: str) -> str:
        """
        Encode string content to base64.
        
        Args:
            content (str): Content to encode
            
        Returns:
            str: Base64 encoded string
        """
        try:
            encoded_bytes = base64.b64encode(content.encode('utf-8'))
            encoded_string = encoded_bytes.decode('ascii')
            
            self.logger.debug(f"Content encoded to base64: {len(content)} chars -> "
                            f"{len(encoded_string)} chars")
            
            return encoded_string
            
        except Exception as e:
            self.logger.error(f"Base64 encoding failed: {e}")
            self.logger.debug(f"Base64 encoding error traceback: {traceback.format_exc()}")
            raise
            
    def read_file_content(self, file_path: Path) -> Optional[str]:
        """
        Read file content with proper error handling.
        
        Args:
            file_path (Path): Path to the file to read
            
        Returns:
            Optional[str]: File content or None if reading failed
        """
        try:
            self.logger.debug(f"Reading file: {file_path}")
            with open(file_path, 'r', encoding='utf-8') as file:
                content = file.read()
                
            self.logger.debug(f"File read successfully: {len(content)} characters")
            return content
            
        except FileNotFoundError:
            self.logger.error(f"File not found: {file_path}")
            return None
            
        except PermissionError:
            self.logger.error(f"Permission denied reading file: {file_path}")
            return None
            
        except UnicodeDecodeError as e:
            self.logger.error(f"Unicode decode error reading file {file_path}: {e}")
            return None
            
        except Exception as e:
            self.logger.error(f"Unexpected error reading file {file_path}: {e}")
            self.logger.debug(f"File read error traceback: {traceback.format_exc()}")
            return None
            
    def write_json_file(self, output_path: Path, data: Dict) -> bool:
        """
        Write JSON data to file with proper error handling.
        
        Args:
            output_path (Path): Path to output JSON file
            data (Dict): Data to write as JSON
            
        Returns:
            bool: True if write was successful, False otherwise
        """
        try:
            self.logger.debug(f"Writing JSON file: {output_path}")
            
            with open(output_path, 'w', encoding='utf-8') as file:
                json.dump(data, file, indent=2, ensure_ascii=False)
                
            file_size = output_path.stat().st_size
            self.logger.info(f"JSON file written successfully: {output_path} ({file_size} bytes)")
            
            return True
            
        except PermissionError:
            self.logger.error(f"Permission denied writing file: {output_path}")
            return False
            
        except OSError as e:
            self.logger.error(f"OS error writing file {output_path}: {e}")
            return False
            
        except Exception as e:
            self.logger.error(f"Unexpected error writing file {output_path}: {e}")
            self.logger.debug(f"File write error traceback: {traceback.format_exc()}")
            return False
            
    def find_css_file(self, html_file: Path) -> Optional[Path]:
        """
        Find the corresponding CSS file for an HTML file.
        
        Args:
            html_file (Path): Path to the HTML file
            
        Returns:
            Optional[Path]: Path to corresponding CSS file or None if not found
        """
        # Get base name without extension
        base_name = html_file.stem
        
        # Look for CSS file with same base name
        css_file = html_file.parent / f"{base_name}.css"
        
        if css_file.exists() and css_file.is_file():
            self.logger.debug(f"Found CSS file: {css_file}")
            return css_file
        else:
            self.logger.warning(f"CSS file not found: {css_file}")
            return None
            
    def process_file_pair(self, html_file: Path) -> bool:
        """
        Process an HTML file and its corresponding CSS file.
        
        Args:
            html_file (Path): Path to the HTML file
            
        Returns:
            bool: True if processing was successful, False otherwise
        """
        file_name = html_file.stem
        self.logger.info(f"Processing file pair: {file_name}")
        
        try:
            # Read HTML file
            html_content = self.read_file_content(html_file)
            if html_content is None:
                self.logger.error(f"Failed to read HTML file: {html_file}")
                self.stats['errors'] += 1
                return False
                
            # Find and read CSS file
            css_file = self.find_css_file(html_file)
            if css_file is None:
                self.logger.warning(f"Skipping {file_name} - no corresponding CSS file found")
                self.stats['skipped'] += 1
                return False
                
            css_content = self.read_file_content(css_file)
            if css_content is None:
                self.logger.error(f"Failed to read CSS file: {css_file}")
                self.stats['errors'] += 1
                return False
                
            # Minify content
            self.logger.debug(f"Minifying HTML content for {file_name}")
            minified_html = self.minify_html(html_content)
            
            self.logger.debug(f"Minifying CSS content for {file_name}")
            minified_css = self.minify_css(css_content)
            
            # Encode to base64
            self.logger.debug(f"Encoding HTML to base64 for {file_name}")
            html_blob = self.encode_to_base64(minified_html)
            
            self.logger.debug(f"Encoding CSS to base64 for {file_name}")
            css_blob = self.encode_to_base64(minified_css)
            
            # Create JSON structure
            json_data = {
                "name": file_name,
                "htmlBlob": html_blob,
                "cssBlob": css_blob
            }
            
            # Write JSON file
            output_file = self.target_dir / f"{file_name}.json"
            success = self.write_json_file(output_file, json_data)
            
            if success:
                self.logger.info(f"Successfully processed: {file_name}")
                self.stats['processed'] += 1
                return True
            else:
                self.logger.error(f"Failed to write JSON file for: {file_name}")
                self.stats['errors'] += 1
                return False
                
        except Exception as e:
            self.logger.error(f"Unexpected error processing {file_name}: {e}")
            self.logger.debug(f"Processing error traceback: {traceback.format_exc()}")
            self.stats['errors'] += 1
            return False
            
    def process_files(self, filenames: Optional[List[str]] = None) -> bool:
        """
        Process all specified HTML/CSS file pairs.
        
        Args:
            filenames (Optional[List[str]]): Specific filenames to process
            
        Returns:
            bool: True if processing completed without critical errors
        """
        self.logger.info("Starting file processing...")
        
        # Validate inputs
        if not self.validate_inputs():
            self.logger.critical("Input validation failed. Aborting.")
            return False
            
        # Validate dependencies (non-critical)
        self.validate_dependencies()
        
        # Get list of HTML files to process
        html_files = self.get_html_files(filenames)
        
        if not html_files:
            self.logger.warning("No HTML files found to process")
            return True
            
        self.stats['total_files'] = len(html_files)
        
        # Process each file pair
        for html_file in html_files:
            self.process_file_pair(html_file)
            
        # Log final statistics
        self.log_final_statistics()
        
        # Return True if at least one file was processed successfully
        return self.stats['processed'] > 0
        
    def log_final_statistics(self):
        """Log final processing statistics."""
        self.logger.info("=== Processing Summary ===")
        self.logger.info(f"Total files found: {self.stats['total_files']}")
        self.logger.info(f"Successfully processed: {self.stats['processed']}")
        self.logger.info(f"Skipped (no CSS): {self.stats['skipped']}")
        self.logger.info(f"Errors: {self.stats['errors']}")
        
        if self.stats['total_files'] > 0:
            success_rate = (self.stats['processed'] / self.stats['total_files']) * 100
            self.logger.info(f"Success rate: {success_rate:.1f}%")
        
        if self.stats['processed'] > 0:
            self.logger.info("Processing completed successfully!")
        elif self.stats['errors'] > 0:
            self.logger.error("Processing completed with errors")
        else:
            self.logger.warning("No files were processed")


def main():
    """
    Main entry point for the script.
    """
    parser = argparse.ArgumentParser(
        description="Process HTML and CSS files into base64 JSON blobs",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Process all HTML files in a directory
  python html_css_processor.py /path/to/source /path/to/target
  
  # Process specific files
  python html_css_processor.py /path/to/source /path/to/target -f template-1 template-2.html
  
  # Use debug logging
  python html_css_processor.py /path/to/source /path/to/target --log-level DEBUG
        """
    )
    
    parser.add_argument(
        'source_dir',
        help='Source directory containing HTML and CSS files'
    )
    
    parser.add_argument(
        'target_dir',
        help='Target directory for output JSON files'
    )
    
    parser.add_argument(
        '-f', '--filenames',
        nargs='*',
        help='Specific filenames to process (with or without .html extension)'
    )
    
    parser.add_argument(
        '--log-level',
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'],
        default='INFO',
        help='Logging level (default: INFO)'
    )
    
    args = parser.parse_args()
    
    # Create processor instance
    processor = HTMLCSSProcessor(
        source_dir=args.source_dir,
        target_dir=args.target_dir,
        log_level=args.log_level
    )
    
    processor.logger.info("HTML/CSS Processor Script Started")
    processor.logger.info(f"Python version: {sys.version}")
    processor.logger.info(f"Platform: {sys.platform}")
    
    try:
        # Process files
        success = processor.process_files(args.filenames)
        
        if success:
            processor.logger.info("Script execution completed successfully")
            sys.exit(0)
        else:
            processor.logger.error("Script execution failed")
            sys.exit(1)
            
    except KeyboardInterrupt:
        processor.logger.info("Script interrupted by user")
        sys.exit(130)
        
    except Exception as e:
        processor.logger.critical(f"Unexpected script error: {e}")
        processor.logger.debug(f"Script error traceback: {traceback.format_exc()}")
        sys.exit(1)
    
    finally:
        processor.logger.info("HTML/CSS Processor Script Ended")


if __name__ == "__main__":
    main()