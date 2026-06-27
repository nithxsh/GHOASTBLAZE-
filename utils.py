def extract_text_from_image(filepath):
    try:
        from winsdk.windows.media.ocr import OcrEngine
        from winsdk.windows.graphics.imaging import BitmapDecoder
        from winsdk.windows.storage import StorageFile
        import asyncio
        
        async def _extract():
            engine = OcrEngine.try_create_from_user_profile_languages()
            if not engine:
                return ""
            file = await StorageFile.get_file_from_path_async(filepath)
            stream = await file.open_async(0)
            decoder = await BitmapDecoder.create_async(stream)
            bitmap = await decoder.get_software_bitmap_async()
            result = await engine.recognize_async(bitmap)
            return result.text
            
        return asyncio.run(_extract())
    except Exception as e:
        print("OCR Error:", e)
        return ""
