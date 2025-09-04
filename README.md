# parse_aic - Claude File Parser

A Python script that parses Claude-generated multi-file content and automatically splits it into proper directory structures. Tired of manually copying and pasting files from Claude responses? This tool automates the process.

## Features

- **Multi-format Support**: Handles JavaScript, TypeScript, Python, CSS, HTML, and more
- **Smart Path Detection**: Automatically identifies file paths from comment headers
- **Directory Creation**: Creates nested directories as needed
- **Overwrite Protection**: Prompts before overwriting existing files
- **Dry Run Mode**: Preview what would be created without making changes
- **Comprehensive Testing**: Built-in test suite with 100% coverage
- **Verbose Logging**: Detailed logging for debugging and transparency

## Installation

1. **Download the script**:
   ```bash
   curl -O https://raw.githubusercontent.com/your-repo/parse_aic/main/parse_aic
   chmod +x parse_aic
   ```

2. **Make it globally accessible** (optional):
   ```bash
   sudo cp parse_aic /usr/local/bin/
   ```

3. **Or use it locally**:
   ```bash
   python3 parse_aic --help
   ```

## Quick Start

1. **Create input file**: Save your Claude-generated multi-file content to `aic.txt`

2. **Run the parser**:
   ```bash
   ./parse_aic
   ```

3. **Files are automatically created** in their proper directory structure!

## Usage

```bash
parse_aic [OPTIONS]
```

### Options

| Option | Description |
|--------|-------------|
| `--test` | Run the comprehensive test suite |
| `--verbose, -v` | Enable verbose logging |
| `--input FILE, -i FILE` | Specify input file (default: `aic.txt`) |
| `--dry-run` | Show what would be created without actually creating files |

### Examples

```bash
# Basic usage with aic.txt
./parse_aic

# Use custom input file
./parse_aic --input my-claude-output.txt

# Preview what would be created
./parse_aic --dry-run --verbose

# Run tests
./parse_aic --test

# Verbose mode for debugging
./parse_aic --verbose
```

## Supported Comment Formats

The script recognizes file paths in these comment styles:

| Language | Format | Example |
|----------|---------|---------|
| JavaScript/TypeScript | `//` | `// src/components/Button.jsx` |
| Python | `#` | `# backend/models/user.py` |
| CSS | `/* */` | `/* styles/main.css */` |
| HTML | `<!-- -->` | `<!-- templates/index.html -->` |
| Shell/YAML | `#` | `# scripts/deploy.sh` |

## Input Format

Your `aic.txt` file should contain content like this:

```
// frontend/src/App.tsx
import React from 'react';

function App() {
  return <div>Hello World</div>;
}

export default App;

# backend/main.py
def main():
    print("Hello from Python!")

if __name__ == "__main__":
    main()

/* styles/global.css */
body {
  margin: 0;
  font-family: Arial, sans-serif;
}
```

This will create:
- `frontend/src/App.tsx`
- `backend/main.py` 
- `styles/global.css`

## File Path Detection

The script intelligently detects valid file paths by:

1. **Comment Recognition**: Identifies comment patterns for different languages
2. **Path Validation**: Ensures the path looks like a real file path
3. **Extension Checking**: Requires a valid file extension
4. **Format Cleaning**: Removes descriptions like `(Updated with new features)`

### Valid Path Examples
- `src/components/Button.tsx`
- `backend/models/user.py`
- `package.json`
- `docs/README.md`

### Invalid Path Examples (Ignored)
- `This is just a comment`
- `TODO: Fix this later`
- `Some random text`

## Directory Structure

The script preserves the full directory structure from the file paths:

```
Input: // frontend/src/components/common/Button.tsx
Output: Creates all directories: frontend/src/components/common/
```

## Error Handling

### File Already Exists
```
File frontend/src/App.tsx already exists. Overwrite? [y/N]: 
```
- Type `y` or `yes` to overwrite
- Any other input skips the file

### Missing Input File
```bash
./parse_aic --input missing.txt
# Error: Input file 'missing.txt' not found.
```

### No Files Found
```
No files found in the input. Make sure your file contains properly formatted file path comments.

Supported comment formats:
  JavaScript/TypeScript: // path/to/file.js
  CSS: /* path/to/file.css */
  HTML: <!-- path/to/file.html -->
  Python: # path/to/file.py
```

## Testing

Run the comprehensive test suite:

```bash
./parse_aic --test
```

The test suite covers:
- ✅ JavaScript/TypeScript comment parsing
- ✅ Python comment parsing  
- ✅ CSS comment parsing
- ✅ HTML comment parsing
- ✅ Mixed comment styles
- ✅ File writing and directory creation
- ✅ Invalid path filtering
- ✅ Path cleaning and normalization
- ✅ Dry run mode
- ✅ Error handling

### Sample Test Output
```
Running test suite...
test_css_comment_parsing (__main__.TestParseAIC) ... ok
test_dry_run_mode (__main__.TestParseAIC) ... ok
test_file_writing (__main__.TestParseAIC) ... ok
test_html_comment_parsing (__main__.TestParseAIC) ... ok
test_invalid_paths_ignored (__main__.TestParseAIC) ... ok
test_javascript_comment_parsing (__main__.TestParseAIC) ... ok
test_mixed_comment_styles (__main__.TestParseAIC) ... ok
test_path_cleaning (__main__.TestParseAIC) ... ok
test_python_comment_parsing (__main__.TestParseAIC) ... ok

----------------------------------------------------------------------
Ran 9 tests in 0.045s

All tests passed!
```

## Verbose Logging

Enable verbose mode to see detailed processing information:

```bash
./parse_aic --verbose
```

Sample verbose output:
```
2024-01-15 10:30:15 - parse_aic - INFO - Reading input file: aic.txt
2024-01-15 10:30:15 - parse_aic - INFO - Starting content parsing  
2024-01-15 10:30:15 - parse_aic - DEBUG - Found new file: src/App.tsx
2024-01-15 10:30:15 - parse_aic - DEBUG - Extracted file: src/App.tsx (15 lines)
2024-01-15 10:30:15 - parse_aic - INFO - Parsing complete. Found 3 files.
2024-01-15 10:30:15 - parse_aic.writer - INFO - Created: src/App.tsx
```

## Common Use Cases

### 1. React + Backend Project
```
// frontend/package.json
{...}

// frontend/src/App.tsx
import React from 'react';

# backend/requirements.txt
flask==2.0.0

# backend/app.py
from flask import Flask
```

### 2. Documentation Site
```
<!-- docs/index.html -->
<!DOCTYPE html>

/* docs/styles.css */
body { margin: 0; }

# docs/build.py
import os
```

### 3. Configuration Files
```
// .gitignore
node_modules/
*.log

# docker-compose.yml
version: '3.8'
services:

/* nginx.conf */
server {
    listen 80;
}
```

## Troubleshooting

### Issue: No files detected
**Solution**: Check your comment format matches supported styles:
```
✅ // src/file.js
✅ # python/file.py  
✅ /* css/file.css */
❌ // Just a regular comment
❌ filepath without comment syntax
```

### Issue: Files created in wrong location
**Solution**: Check your current directory. The script creates files relative to where you run it:
```bash
pwd  # Should be your project root
./parse_aic
```

### Issue: Permission denied
**Solution**: Ensure you have write permissions in the target directory:
```bash
chmod +w .
./parse_aic
```

## Advanced Usage

### Custom Processing Script
You can extend the parser for custom workflows:

```python
from parse_aic import FileParser, FileWriter

# Custom processing
parser = FileParser(verbose=True)
files = parser.parse_content(your_content)

# Filter files
js_files = [(path, content) for path, content in files if path.endswith('.js')]

# Custom writer with processing
writer = FileWriter(verbose=True)  
writer.write_files(js_files, base_path='./custom-output')
```

### Integration with CI/CD
```bash
#!/bin/bash
# Auto-deploy script

# Download latest Claude output
curl -o aic.txt "$CLAUDE_OUTPUT_URL"

# Parse and deploy
./parse_aic --verbose
git add .
git commit -m "Auto-update from Claude"
git push
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Ensure all tests pass: `./parse_aic --test`
5. Submit a pull request

## License

MIT License - feel free to use this in your projects!

## Changelog

### v1.0.0 (2024-01-15)
- Initial release
- Support for JavaScript, Python, CSS, HTML comments
- Comprehensive test suite
- Dry run mode
- Verbose logging
- Overwrite protection