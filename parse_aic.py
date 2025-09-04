#!/usr/bin/env python3
"""
parse_aic - Parse Claude-generated files and split them into proper directory structure.

Usage:
    parse_aic [--test] [--verbose] [--input FILE] [--dry-run]
    
Options:
    --test      Run the test suite
    --verbose   Enable verbose logging
    --input     Specify input file (default: aic.txt)
    --dry-run   Show what would be created without actually creating files
"""

import os
import re
import sys
import argparse
import logging
from pathlib import Path
from typing import List, Tuple, Optional, Dict, Any
import unittest
import tempfile
import shutil
from datetime import datetime


class FileParser:
    """Parses Claude-generated multi-file content and extracts individual files."""
    
    # Comment patterns for different file types
    COMMENT_PATTERNS = {
        'js': r'^\s*//\s*(.+)$',
        'ts': r'^\s*//\s*(.+)$', 
        'jsx': r'^\s*//\s*(.+)$',
        'tsx': r'^\s*//\s*(.+)$',
        'css': r'^\s*/\*\s*(.+?)\s*\*/$',
        'html': r'^\s*<!--\s*(.+?)\s*-->$',
        'py': r'^\s*#\s*(.+)$',
        'sh': r'^\s*#\s*(.+)$',
        'yaml': r'^\s*#\s*(.+)$',
        'yml': r'^\s*#\s*(.+)$',
        'json': r'^\s*//\s*(.+)$',  # Non-standard but sometimes used
        'md': r'^\s*<!--\s*(.+?)\s*-->$',
    }
    
    def __init__(self, verbose: bool = False):
        self.verbose = verbose
        self.logger = self._setup_logger()
        
    def _setup_logger(self) -> logging.Logger:
        """Set up logging configuration."""
        logger = logging.getLogger('parse_aic')
        logger.setLevel(logging.DEBUG if self.verbose else logging.INFO)
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            
        return logger
    
    def parse_content(self, content: str) -> List[Tuple[str, str]]:
        """
        Parse the content and extract files.
        
        Returns:
            List of tuples: (file_path, file_content)
        """
        self.logger.info("Starting content parsing")
        files = []
        lines = content.split('\n')
        current_file_path = None
        current_file_content = []
        
        i = 0
        while i < len(lines):
            line = lines[i]
            
            # Check if this line contains a file path comment
            file_path = self._extract_file_path(line)
            
            if file_path:
                # Save previous file if it exists
                if current_file_path and current_file_content:
                    files.append((current_file_path, '\n'.join(current_file_content)))
                    self.logger.debug(f"Extracted file: {current_file_path} ({len(current_file_content)} lines)")
                
                # Start new file
                current_file_path = file_path
                current_file_content = [line]  # Include the comment line
                self.logger.debug(f"Found new file: {file_path}")
                
            elif current_file_path:
                # Add line to current file
                current_file_content.append(line)
            
            i += 1
        
        # Don't forget the last file
        if current_file_path and current_file_content:
            files.append((current_file_path, '\n'.join(current_file_content)))
            self.logger.debug(f"Extracted final file: {current_file_path} ({len(current_file_content)} lines)")
        
        self.logger.info(f"Parsing complete. Found {len(files)} files.")
        return files
    
    def _extract_file_path(self, line: str) -> Optional[str]:
        """Extract file path from a comment line."""
        line = line.strip()
        
        # Try each comment pattern
        for file_ext, pattern in self.COMMENT_PATTERNS.items():
            match = re.match(pattern, line)
            if match:
                potential_path = match.group(1).strip()
                
                # Check if it looks like a file path
                if self._is_valid_file_path(potential_path):
                    return potential_path
        
        return None
    
    def _is_valid_file_path(self, path: str) -> bool:
        """Check if a string looks like a valid file path."""
        # Must contain a file extension
        if '.' not in path:
            return False
            
        # Must not be just a comment
        if not ('/' in path or '\\' in path):
            # Could be a root file like "package.json"
            if not re.match(r'^[a-zA-Z0-9._-]+\.[a-zA-Z0-9]+$', path):
                return False
        
        # Should not contain spaces in the middle (except for descriptions)
        if ' ' in path and not path.endswith(')'):
            return False
            
        # Remove any description in parentheses
        path_clean = re.sub(r'\s*\([^)]*\)$', '', path)
        
        # Must have valid characters for a file path
        if not re.match(r'^[a-zA-Z0-9._/-]+$', path_clean):
            return False
            
        return True


class FileWriter:
    """Handles writing files to the file system."""
    
    def __init__(self, dry_run: bool = False, verbose: bool = False):
        self.dry_run = dry_run
        self.verbose = verbose
        self.logger = self._setup_logger()
        
    def _setup_logger(self) -> logging.Logger:
        """Set up logging configuration."""
        logger = logging.getLogger('parse_aic.writer')
        logger.setLevel(logging.DEBUG if self.verbose else logging.INFO)
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            
        return logger
    
    def write_files(self, files: List[Tuple[str, str]], base_path: str = '.') -> Dict[str, Any]:
        """
        Write files to the file system.
        
        Returns:
            Dictionary with statistics about the operation.
        """
        stats = {
            'created': 0,
            'overwritten': 0,
            'skipped': 0,
            'errors': 0,
            'files': []
        }
        
        base_path = Path(base_path)
        
        for file_path, content in files:
            try:
                full_path = base_path / file_path
                
                # Clean the path and remove any description
                clean_path = self._clean_file_path(str(full_path))
                full_path = Path(clean_path)
                
                self.logger.debug(f"Processing file: {full_path}")
                
                # Create directories if they don't exist
                if not self.dry_run:
                    full_path.parent.mkdir(parents=True, exist_ok=True)
                else:
                    self.logger.info(f"[DRY RUN] Would create directory: {full_path.parent}")
                
                # Check if file exists
                if full_path.exists() and not self.dry_run:
                    response = input(f"File {full_path} already exists. Overwrite? [y/N]: ")
                    if response.lower() not in ['y', 'yes']:
                        self.logger.info(f"Skipped: {full_path}")
                        stats['skipped'] += 1
                        stats['files'].append({'path': str(full_path), 'action': 'skipped'})
                        continue
                    else:
                        stats['overwritten'] += 1
                        action = 'overwritten'
                else:
                    stats['created'] += 1
                    action = 'created'
                
                # Write file
                if not self.dry_run:
                    with open(full_path, 'w', encoding='utf-8') as f:
                        f.write(content)
                    self.logger.info(f"{'Overwrote' if action == 'overwritten' else 'Created'}: {full_path}")
                else:
                    self.logger.info(f"[DRY RUN] Would {action}: {full_path}")
                
                stats['files'].append({'path': str(full_path), 'action': action})
                
            except Exception as e:
                self.logger.error(f"Error processing {file_path}: {str(e)}")
                stats['errors'] += 1
                stats['files'].append({'path': file_path, 'action': 'error', 'error': str(e)})
        
        return stats
    
    def _clean_file_path(self, file_path: str) -> str:
        """Clean file path by removing descriptions and normalizing."""
        # Remove descriptions in parentheses
        clean_path = re.sub(r'\s*\([^)]*\)$', '', file_path)
        
        # Normalize path separators
        clean_path = clean_path.replace('\\', '/')
        
        # Remove any leading/trailing whitespace
        clean_path = clean_path.strip()
        
        return clean_path


class TestParseAIC(unittest.TestCase):
    """Test suite for parse_aic functionality."""
    
    def setUp(self):
        """Set up test environment."""
        self.test_dir = tempfile.mkdtemp()
        self.parser = FileParser(verbose=True)
        self.writer = FileWriter(dry_run=False, verbose=True)
        
    def tearDown(self):
        """Clean up test environment."""
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)
    
    def test_javascript_comment_parsing(self):
        """Test parsing JavaScript-style comments."""
        content = '''// src/components/Button.js
export const Button = () => {
    return <button>Click me</button>;
};

// src/utils/helpers.js
export const formatDate = (date) => {
    return date.toISOString();
};'''
        
        files = self.parser.parse_content(content)
        self.assertEqual(len(files), 2)
        self.assertEqual(files[0][0], 'src/components/Button.js')
        self.assertEqual(files[1][0], 'src/utils/helpers.js')
        self.assertIn('export const Button', files[0][1])
        self.assertIn('export const formatDate', files[1][1])
    
    def test_css_comment_parsing(self):
        """Test parsing CSS-style comments."""
        content = '''/* src/styles/main.css */
body {
    margin: 0;
    padding: 0;
}

/* src/styles/components.css */
.button {
    background: blue;
}'''
        
        files = self.parser.parse_content(content)
        self.assertEqual(len(files), 2)
        self.assertEqual(files[0][0], 'src/styles/main.css')
        self.assertEqual(files[1][0], 'src/styles/components.css')
    
    def test_html_comment_parsing(self):
        """Test parsing HTML-style comments."""
        content = '''<!-- public/index.html -->
<!DOCTYPE html>
<html>
<head>
    <title>Test</title>
</head>
</html>

<!-- templates/header.html -->
<header>
    <h1>Header</h1>
</header>'''
        
        files = self.parser.parse_content(content)
        self.assertEqual(len(files), 2)
        self.assertEqual(files[0][0], 'public/index.html')
        self.assertEqual(files[1][0], 'templates/header.html')
    
    def test_python_comment_parsing(self):
        """Test parsing Python-style comments."""
        content = '''# src/main.py
def main():
    print("Hello, World!")

if __name__ == "__main__":
    main()

# tests/test_main.py
import unittest

class TestMain(unittest.TestCase):
    def test_main(self):
        self.assertTrue(True)'''
        
        files = self.parser.parse_content(content)
        self.assertEqual(len(files), 2)
        self.assertEqual(files[0][0], 'src/main.py')
        self.assertEqual(files[1][0], 'tests/test_main.py')
    
    def test_mixed_comment_styles(self):
        """Test parsing mixed comment styles."""
        content = '''// package.json
{
    "name": "test-project",
    "version": "1.0.0"
}

# requirements.txt
flask==2.0.0
requests>=2.25.0

/* src/style.css */
.container {
    width: 100%;
}

<!-- index.html -->
<!DOCTYPE html>
<html></html>'''
        
        files = self.parser.parse_content(content)
        self.assertEqual(len(files), 4)
        expected_paths = ['package.json', 'requirements.txt', 'src/style.css', 'index.html']
        actual_paths = [f[0] for f in files]
        self.assertEqual(actual_paths, expected_paths)
    
    def test_file_writing(self):
        """Test file writing functionality."""
        files = [
            ('test_file.txt', 'This is a test file.'),
            ('subdir/another_file.py', '# This is a Python file\nprint("Hello")')
        ]
        
        stats = self.writer.write_files(files, self.test_dir)
        
        self.assertEqual(stats['created'], 2)
        self.assertEqual(stats['errors'], 0)
        
        # Check files were created
        test_file = Path(self.test_dir) / 'test_file.txt'
        python_file = Path(self.test_dir) / 'subdir/another_file.py'
        
        self.assertTrue(test_file.exists())
        self.assertTrue(python_file.exists())
        
        # Check content
        with open(test_file, 'r') as f:
            self.assertEqual(f.read(), 'This is a test file.')
    
    def test_invalid_paths_ignored(self):
        """Test that invalid file paths are ignored."""
        content = '''// This is just a comment
This is regular content.

// src/valid-file.js
const x = 1;

// Another random comment without a path
More content here.'''
        
        files = self.parser.parse_content(content)
        self.assertEqual(len(files), 1)
        self.assertEqual(files[0][0], 'src/valid-file.js')
    
    def test_path_cleaning(self):
        """Test that file paths are cleaned properly."""
        test_path = 'src/components/Button.tsx (Updated with new features)'
        cleaned = self.writer._clean_file_path(test_path)
        self.assertEqual(cleaned, 'src/components/Button.tsx')
    
    def test_dry_run_mode(self):
        """Test dry run mode doesn't create files."""
        dry_writer = FileWriter(dry_run=True, verbose=True)
        files = [('test_dry_run.txt', 'This should not be created.')]
        
        stats = dry_writer.write_files(files, self.test_dir)
        
        # File should not exist
        test_file = Path(self.test_dir) / 'test_dry_run.txt'
        self.assertFalse(test_file.exists())
        
        # But stats should show it would have been created
        self.assertEqual(stats['created'], 1)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(description='Parse Claude-generated files')
    parser.add_argument('--test', action='store_true', help='Run test suite')
    parser.add_argument('--verbose', '-v', action='store_true', help='Enable verbose logging')
    parser.add_argument('--input', '-i', default='aic.txt', help='Input file (default: aic.txt)')
    parser.add_argument('--dry-run', action='store_true', help='Show what would be done without doing it')
    
    args = parser.parse_args()
    
    if args.test:
        # Run test suite
        print("Running test suite...")
        test_loader = unittest.TestLoader()
        test_suite = test_loader.loadTestsFromTestCase(TestParseAIC)
        test_runner = unittest.TextTestRunner(verbosity=2)
        result = test_runner.run(test_suite)
        
        if result.wasSuccessful():
            print("\nAll tests passed!")
            return 0
        else:
            print(f"\n{len(result.failures)} test(s) failed, {len(result.errors)} error(s)")
            return 1
    
    # Normal operation
    input_file = args.input
    
    if not os.path.exists(input_file):
        print(f"Error: Input file '{input_file}' not found.")
        print(f"Please create '{input_file}' with your Claude-generated content.")
        return 1
    
    # Set up logging
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    logger = logging.getLogger('parse_aic')
    
    try:
        # Read input file
        logger.info(f"Reading input file: {input_file}")
        with open(input_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        if not content.strip():
            print(f"Error: Input file '{input_file}' is empty.")
            return 1
        
        # Parse content
        parser = FileParser(verbose=args.verbose)
        files = parser.parse_content(content)
        
        if not files:
            print("No files found in the input. Make sure your file contains properly formatted file path comments.")
            print("\nSupported comment formats:")
            print("  JavaScript/TypeScript: // path/to/file.js")
            print("  CSS: /* path/to/file.css */")
            print("  HTML: <!-- path/to/file.html -->")
            print("  Python: # path/to/file.py")
            return 1
        
        print(f"\nFound {len(files)} file(s) to process:")
        for i, (path, _) in enumerate(files, 1):
            print(f"  {i}. {path}")
        
        # Write files
        writer = FileWriter(dry_run=args.dry_run, verbose=args.verbose)
        stats = writer.write_files(files)
        
        # Print summary
        print(f"\nOperation complete:")
        print(f"  Created: {stats['created']}")
        print(f"  Overwritten: {stats['overwritten']}")
        print(f"  Skipped: {stats['skipped']}")
        print(f"  Errors: {stats['errors']}")
        
        if args.dry_run:
            print("\n[DRY RUN] No files were actually created or modified.")
        
        return 0 if stats['errors'] == 0 else 1
        
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1


if __name__ == '__main__':
    sys.exit(main())