# Face DB Web - 顔認識タグ付けシステム

動画から人物の顔を自動検出・認識し、タグ付けを行うWebアプリケーションです。

## 機能

- 🎬 **動画アップロード**: MP4/MKV形式の動画をアップロード
- 👤 **自動顔認識**: 動画内の人物を自動検出・識別
- 🏷️ **自動タグ付け**: 既知の人物には自動でタグを付与
- ✏️ **手動タグ付け**: 未知の人物には手動で名前・備考を設定
- 🔗 **人物統合**: 誤って別人と判定された同一人物を統合
- 📊 **進捗確認**: バックグラウンド処理の進行状況をリアルタイム表示
- 🔒 **パスワード認証**: シンプルなアクセス制限

## 技術スタック

| レイヤー | 技術 |
|---------|------|
| **コンテナ** | Docker + docker-compose |
| **フロントエンド** | React + Vite |
| **バックエンド** | Python FastAPI |
| **顔認識** | InsightFace (ONNX Runtime + CUDA) |
| **ジョブキュー** | Celery + Redis |
| **データベース** | PostgreSQL |
| **認証** | JWT |

## システム要件

- Windows 11
- NVIDIA GPU（RTX 2080Ti以上推奨）
- Docker Desktop with WSL2
- NVIDIA Container Toolkit

## システムアーキテクチャ

```mermaid
graph TB
    subgraph "Docker Compose"
        subgraph "Frontend Container"
            UI[React App<br/>Vite Dev Server]
        end
        
        subgraph "Backend Container - GPU"
            API[FastAPI Server]
            Worker[Celery Worker<br/>顔認識処理]
        end
        
        subgraph "Data Layer"
            Redis[(Redis<br/>ジョブキュー)]
            DB[(PostgreSQL<br/>メタデータ)]
            Storage[Volume<br/>動画・顔画像]
        end
    end
    
    Browser[ブラウザ] --> UI
    UI --> API
    API --> Redis
    API --> DB
    Worker --> Redis
    Worker --> DB
    Worker --> Storage
    API --> Storage
```

## ディレクトリ構造

```
face_db_web/
├── docker-compose.yml
├── .env.example              # 環境変数テンプレート
├── .env                      # 実際の環境変数（Git管理外）
├── .gitignore
├── README.md
│
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/
│       ├── main.py           # FastAPIエントリポイント
│       ├── config.py         # 設定管理
│       ├── database.py       # DB接続
│       ├── models/           # SQLAlchemyモデル
│       ├── schemas/          # Pydanticスキーマ
│       ├── routers/          # APIルーター
│       ├── services/         # ビジネスロジック
│       └── workers/          # Celeryタスク
│
├── frontend/
│   ├── Dockerfile
│   ├── package.json
│   ├── vite.config.js
│   └── src/
│       ├── main.jsx
│       ├── App.jsx
│       ├── components/
│       ├── pages/
│       └── services/
│
└── data/                     # Volumeマウント先（Git管理外）
    ├── videos/               # アップロード動画
    ├── faces/                # 抽出した顔画像
    └── models/               # 顔認識モデルキャッシュ
```

## データベース設計

```mermaid
erDiagram
    persons ||--o{ face_embeddings : has
    persons ||--o{ video_appearances : appears_in
    videos ||--o{ video_appearances : contains
    videos ||--o{ processing_jobs : processed_by

    persons {
        int id PK
        string name
        string note
        string thumbnail_path
        datetime created_at
        datetime updated_at
    }

    face_embeddings {
        int id PK
        int person_id FK
        blob embedding "512次元ベクトル"
        string source_image_path
        datetime created_at
    }

    videos {
        int id PK
        string filename
        string original_name
        string file_path
        int duration_seconds
        string status "pending/processing/completed/failed"
        datetime uploaded_at
        datetime processed_at
    }

    video_appearances {
        int id PK
        int video_id FK
        int person_id FK
        float timestamp_start
        float timestamp_end
        float confidence
        string face_image_path
    }

    processing_jobs {
        int id PK
        int video_id FK
        string status "queued/processing/completed/failed"
        int progress_percent
        string error_message
        datetime started_at
        datetime completed_at
    }
```

## 画面構成

| 画面 | 機能 |
|------|------|
| **ログイン** | パスワード入力のみのシンプルな認証画面 |
| **ダッシュボード** | 処理状況サマリー、最近の検出人物 |
| **動画アップロード** | ドラッグ&ドロップで動画アップロード |
| **処理状況** | 各動画の処理進捗（プログレスバー表示） |
| **人物一覧** | 登録済み人物のグリッド表示、検索、絞り込み |
| **人物詳細/編集** | 名前・備考の編集、出演動画一覧 |
| **人物統合** | 同一人物の選択・統合操作 |

## セットアップ

### 1. リポジトリのクローン

```bash
git clone https://github.com/yourusername/face_db_web.git
cd face_db_web
```

### 2. 環境変数の設定

```bash
cp .env.example .env
# .env ファイルを編集してパスワード等を設定
```

### 3. Dockerコンテナの起動

```bash
docker-compose up -d
```

### 4. ブラウザでアクセス

http://localhost:3000 にアクセス

## 使い方

1. **ログイン**: 設定したパスワードでログイン
2. **動画アップロード**: MP4またはMKV形式の動画をアップロード
3. **処理待ち**: バックグラウンドで顔認識処理が実行される
4. **人物確認**: 検出された人物を確認し、未知の人物に名前を付ける
5. **人物統合**: 必要に応じて同一人物を統合

## ライセンス

MIT License
