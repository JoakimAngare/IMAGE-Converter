# Image Converter

A simple desktop application for converting images between multiple formats.

## Features

* Convert single images
* Batch convert multiple images
* Preview input and output images
* Supports PNG, JPEG, BMP, GIF, TIFF, WEBP, ICO
* Adjustable quality (JPEG & WEBP)
* Drag & drop support (optional)
* Dark / light theme

## Requirements

* Python 3.9+

## Install dependencies

```bash
pip install pillow sv-ttk tkinterdnd2
```

## Run the app

```bash
python png_to_ico.py
```

## Notes

* Settings are stored locally in `image_converter_settings.json`
* Drag & drop requires `tkinterdnd2`
