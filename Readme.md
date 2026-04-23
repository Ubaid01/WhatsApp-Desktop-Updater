# WhatsApp Desktop Auto-Updater

This is a Python-based utility to auto-update WhatsApp Desktop using the official Microsoft CDN without relying on the Microsoft Store.

## Notes
- Requires internet connection
- Fetches latest WhatsApp version
- Can also install other Microsoft Store apps by modifying the `MS_STORE_LINK` variable
- Script uses Selenium to fetch download links and installs automatically
- Runs PowerShell commands for installation
- Detects installed version and handles dependencies (WindowsAppRuntime)

## Requirements
Ensure `winget` is installed on your system. If not, install it from [here](https://github.com/microsoft/winget-cli/releases/latest). 
Then install dependencies and run the script:
```bash
pip install -r reqs.txt
python main.py
```

Important:
- Install the file ending with **.msixbundle** for `winget`
- Ignore `.zip` and `Source code` downloads


## Contributing
This is an open-source script! Contributions are highly encouraged.
If you find bugs, have suggestions, or want to improve the project (like multi-platform support), feel free to open an issue or submit a pull request.