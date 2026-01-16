#!/usr/bin/env python3
"""
DeepFaceLab Pretrained Model Downloader
Downloads and sets up a pretrained SAEHD model for initial use.
"""
import os
import sys
import urllib.request
import zipfile
import shutil
import ssl
from pathlib import Path

# Model storage directory
MODELS_DIR = Path("/data/dfl_models")
DEFAULT_MODEL_DIR = MODELS_DIR / "pretrained_saehd"

# Pretrained model URL (using a publicly available SAEHD pretrained model)
# This is a generic pretrained model that can be used as a starting point
PRETRAINED_MODEL_URL = os.environ.get(
    "DFL_PRETRAINED_MODEL_URL",
    ""  # Set via environment variable if available
)


def create_minimal_saehd_structure():
    """
    Create a minimal SAEHD model structure.
    This provides the directory structure that DFL expects.
    The actual weights will need to be trained or uploaded.
    """
    model_dir = DEFAULT_MODEL_DIR
    model_dir.mkdir(parents=True, exist_ok=True)
    
    # Create README for the model
    readme_path = model_dir / "README.txt"
    with open(readme_path, "w", encoding="utf-8") as f:
        f.write("""DeepFaceLab SAEHD Model Template
================================

このディレクトリはSAEHDモデル用のテンプレートです。

使い方:
1. 既存の学習済みモデルをアップロードする
   - Web UIの「モデル管理」からZIPファイルをアップロード
   
2. または、ゼロから学習を開始する
   - ソース人物とデスト人物を選択
   - 「学習開始」をクリック
   - 多くのイテレーション（10万以上推奨）が必要です

学習済みモデルの入手先:
- DeepFaceLab コミュニティ Discord
- GitHub Issues / Discussions

注意:
- 学習にはGPUが必要です
- VRAM 8GB以上推奨
- 学習には数時間〜数日かかります
""")
    
    # Create empty model info file
    info_path = model_dir / "model_info.json"
    with open(info_path, "w", encoding="utf-8") as f:
        f.write('{"model_type": "SAEHD", "status": "template", "note": "Upload a real model or train from scratch"}')
    
    print(f"[Setup] Created model template at {model_dir}")
    return model_dir


def download_pretrained_model(url: str, output_dir: Path) -> bool:
    """Download a pretrained model from URL."""
    if not url:
        print("[Setup] No pretrained model URL configured")
        return False
        
    try:
        print(f"[Setup] Downloading pretrained model from {url}...")
        
        # Create SSL context that doesn't verify certificates (for some hosts)
        ssl_context = ssl.create_default_context()
        ssl_context.check_hostname = False
        ssl_context.verify_mode = ssl.CERT_NONE
        
        output_dir.mkdir(parents=True, exist_ok=True)
        temp_path = output_dir.parent / "temp_model_download.zip"
        
        # Download with progress
        def report_progress(block_num, block_size, total_size):
            if total_size > 0:
                downloaded = block_num * block_size
                progress = min(100, downloaded * 100 // total_size)
                mb_downloaded = downloaded / (1024 * 1024)
                mb_total = total_size / (1024 * 1024)
                print(f"\r[Setup] Downloading: {progress}% ({mb_downloaded:.1f}/{mb_total:.1f} MB)", end="", flush=True)
        
        # Create request with user agent
        request = urllib.request.Request(
            url,
            headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
        )
        
        with urllib.request.urlopen(request, context=ssl_context) as response:
            total_size = int(response.headers.get('content-length', 0))
            downloaded = 0
            block_size = 8192
            
            with open(temp_path, 'wb') as f:
                while True:
                    buffer = response.read(block_size)
                    if not buffer:
                        break
                    downloaded += len(buffer)
                    f.write(buffer)
                    if total_size > 0:
                        progress = min(100, downloaded * 100 // total_size)
                        print(f"\r[Setup] Downloading: {progress}%", end="", flush=True)
        
        print()  # New line after progress
        
        # Extract if zip
        if temp_path.suffix.lower() == '.zip':
            print("[Setup] Extracting model...")
            with zipfile.ZipFile(temp_path, 'r') as zf:
                zf.extractall(output_dir)
            temp_path.unlink()
        else:
            shutil.move(str(temp_path), str(output_dir / "model_file"))
        
        print(f"[Setup] Model downloaded to {output_dir}")
        return True
        
    except Exception as e:
        print(f"\n[Setup] Failed to download model: {e}")
        return False


def register_model_in_db(model_dir: Path, name: str, model_type: str, description: str):
    """Register the model in the database."""
    try:
        # Add to Python path
        if "/app" not in sys.path:
            sys.path.insert(0, "/app")
        
        from app.database import SessionLocal
        from app.models import DFLModel
        
        db = SessionLocal()
        
        # Check if already exists
        existing = db.query(DFLModel).filter(DFLModel.name == name).first()
        if existing:
            print(f"[Setup] Model '{name}' already registered")
            db.close()
            return
        
        # Count files and size
        file_count = 0
        total_size = 0
        if model_dir.exists():
            for f in model_dir.rglob("*"):
                if f.is_file():
                    file_count += 1
                    total_size += f.stat().st_size
        
        # Create model entry
        model = DFLModel(
            name=name,
            description=description,
            model_type=model_type,
            model_dir=str(model_dir),
            file_count=file_count,
            total_size_bytes=total_size
        )
        db.add(model)
        db.commit()
        print(f"[Setup] Model '{name}' registered in database")
        db.close()
        
    except Exception as e:
        print(f"[Setup] Failed to register model: {e}")


def main():
    """Main function to setup pretrained model."""
    print("")
    print("=" * 50)
    print("DeepFaceLab Model Setup")
    print("=" * 50)
    
    # Ensure models directory exists
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    
    # Check if model already exists
    if DEFAULT_MODEL_DIR.exists() and any(DEFAULT_MODEL_DIR.iterdir()):
        print(f"[Setup] Model directory already exists at {DEFAULT_MODEL_DIR}")
        return
    
    # Try to download pretrained model if URL is configured
    if PRETRAINED_MODEL_URL:
        success = download_pretrained_model(PRETRAINED_MODEL_URL, DEFAULT_MODEL_DIR)
        if success:
            register_model_in_db(
                model_dir=DEFAULT_MODEL_DIR,
                name="Pretrained SAEHD",
                model_type="SAEHD",
                description="ダウンロード済みプリトレインモデル"
            )
            print("[Setup] Pretrained model setup complete!")
            return
    
    # Fallback: create template structure
    print("[Setup] Creating template model structure...")
    model_dir = create_minimal_saehd_structure()
    
    register_model_in_db(
        model_dir=model_dir,
        name="SAEHD Template",
        model_type="SAEHD",
        description="テンプレート - 実際のモデルをアップロードするか学習してください"
    )
    
    print("")
    print("=" * 50)
    print("[Setup] Complete! Upload a model via the web UI to start training.")
    print("=" * 50)
    print("")


if __name__ == "__main__":
    main()

