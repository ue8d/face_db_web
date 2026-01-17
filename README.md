# Face DB Web - 顔認識タグ付けシステム

動画から人物の顔を自動検出・認識し、タグ付けを行うWebアプリケーションです。
DeepFaceLab連携により、顔学習・フェイススワップ用データセット作成も可能です。

## 機能

### 基本機能
- 🎬 **動画アップロード**: MP4/MKV形式の動画をアップロード
- 👤 **自動顔認識**: 動画内の人物を自動検出・識別
- 🏷️ **自動タグ付け**: 既知の人物には自動でタグを付与
- ✏️ **手動タグ付け**: 未知の人物には手動で名前・備考を設定
- 🔗 **人物統合**: 誤って別人と判定された同一人物を統合
- 📊 **進捗確認**: バックグラウンド処理の進行状況をリアルタイム表示
- 🔒 **パスワード認証**: シンプルなアクセス制限

### DeepFaceLab連携 🆕
- 🎭 **モデル管理**: 学習済みSAEHDモデルのアップロード・管理
- 🏋️ **モデル学習**: GPUを使用したDFL学習の実行
- 📤 **顔画像エクスポート**: 登録人物の顔画像をZIPでダウンロード
- 🎥 **動画からの顔抽出**: 動画から特定人物の顔を512x512で抽出

## 技術スタック

| レイヤー | 技術 |
|---------|------|
| **コンテナ** | Docker + docker-compose |
| **フロントエンド** | React + Vite |
| **バックエンド** | Python FastAPI |
| **顔認識** | InsightFace (ONNX Runtime + CUDA) |
| **DFL学習** | DeepFaceLab + TensorFlow |
| **ジョブキュー** | Celery + Redis |
| **データベース** | PostgreSQL |
| **認証** | JWT |

## システム要件

- Windows 11 / Linux
- NVIDIA GPU（RTX 2080Ti以上推奨、VRAM 8GB以上）
- Docker Desktop with WSL2 (Windows) または Docker (Linux)
- NVIDIA Container Toolkit

## セットアップ

### 1. リポジトリのクローン

```bash
git clone https://github.com/yourusername/face_db_web.git
cd face_db_web
```

### 2. 環境変数の設定

```bash
cp .env.example .env
```

`.env`ファイルを編集:
```
APP_PASSWORD=your_password_here
SECRET_KEY=your-random-secret-key
DFL_PRETRAINED_MODEL_URL=  # オプション: プリトレインモデルのURL
```

### 3. Dockerコンテナの起動

```bash
docker-compose up -d --build
```

> ⚠️ **初回ビルドは15-30分程度かかります**（TensorFlow、DeepFaceLabのインストール）

### 4. ブラウザでアクセス

http://localhost:3000 にアクセス

---

## 使い方

### 基本的な顔認識ワークフロー

1. **ログイン**: 設定したパスワードでログイン
2. **動画アップロード**: MP4またはMKV形式の動画をアップロード
3. **処理待ち**: バックグラウンドで顔認識処理が実行される
4. **人物確認**: 検出された人物を確認し、未知の人物に名前を付ける
5. **人物統合**: 必要に応じて同一人物を統合

### DeepFaceLab学習ワークフロー 🆕

#### Step 1: モデルの準備

**方法A: 既存モデルをアップロード**
1. サイドバーから「🎭 DeepFaceLab」をクリック
2. 「モデル管理」セクションでモデル名を入力
3. 学習済みモデルのZIPファイルを選択してアップロード

**方法B: プリトレインモデルを使用**
1. `.env`に`DFL_PRETRAINED_MODEL_URL`を設定してコンテナを再起動
2. 起動時に自動でダウンロードされる

#### Step 2: 顔画像の準備

**登録済み人物の顔を使用:**
- 「人物一覧」で対象人物を確認
- 十分な顔画像（50枚以上推奨）が登録されていることを確認

**動画から新規抽出:**
1. 「DeepFaceLab」ページの「動画から顔抽出」セクション
2. 動画と対象人物を選択
3. 「抽出開始」→完了後ZIPダウンロード

#### Step 3: 学習の実行

1. 「モデル学習」セクションで以下を選択:
   - **使用モデル**: アップロードしたSAEHDモデル
   - **ソース人物**: 置き換える顔（src）
   - **デスト人物**: 置き換え先の顔（dst）
   - **バッチサイズ**: 8（デフォルト）
   - **目標イテレーション**: 10,000〜100,000

2. 「学習開始」をクリック

3. 進捗を確認:
   - 現在のイテレーション
   - ロス値（src_loss / dst_loss）
   - 進捗バー

4. 必要に応じて「停止」ボタンで中断可能

---

## プリトレインモデルの入手先

DeepFaceLabの学習済みモデルは以下から入手できます:

| ソース | 説明 |
|--------|------|
| [DeepFaceLab公式 (Mega.nz)](https://mega.nz/folder/Po0nGQrA#dbbttiNWojCt8jzD4xYaPw) | Windows版に含まれるpretrained_models |
| [DeepFaceLab Discord](https://discord.gg/rxa7h9M6rH) | コミュニティ共有モデル |
| 自作 | ローカルDFL環境で学習したモデル |

> ⚠️ 学習済みモデルの著作権・利用規約を確認してください

---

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
| **DeepFaceLab** | モデル管理、学習、顔抽出 🆕 |

---

## ディレクトリ構造

```
face_db_web/
├── docker-compose.yml
├── .env.example              # 環境変数テンプレート
├── .env                      # 実際の環境変数（Git管理外）
├── README.md
│
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/
│       ├── main.py           # FastAPIエントリポイント
│       ├── routers/          # APIルーター
│       │   └── dfl.py        # DeepFaceLab API
│       ├── workers/          # Celeryタスク
│       │   ├── dfl_processor.py  # 顔抽出
│       │   └── dfl_trainer.py    # 学習実行
│       └── scripts/
│           └── setup_pretrained_model.py
│
├── frontend/
│   └── src/
│       └── pages/
│           └── DeepFaceLab.jsx  # DFLページ
│
└── data/                     # Volumeマウント先（Git管理外）
    ├── videos/               # アップロード動画
    ├── faces/                # 抽出した顔画像
    ├── models/               # 顔認識モデルキャッシュ
    ├── dfl_models/           # DFLモデル保存先
    ├── dfl_exports/          # エクスポートファイル
    └── dfl_workspaces/       # 学習ワークスペース
```

---

## データベース設計

```mermaid
erDiagram
    persons ||--o{ face_embeddings : has
    persons ||--o{ video_appearances : appears_in
    videos ||--o{ video_appearances : contains
    videos ||--o{ processing_jobs : processed_by
    dfl_models ||--o{ dfl_training_jobs : uses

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
        string status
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
        string status
        int progress_percent
        string error_message
        datetime started_at
        datetime completed_at
    }

    dfl_models {
        int id PK
        string name
        string model_type
        string model_dir
        int file_count
        int total_size_bytes
    }

    dfl_training_jobs {
        int id PK
        int model_id FK
        int src_person_id FK
        int dst_person_id FK
        int batch_size
        int target_iterations
        string status
        int current_iteration
        float loss_src
        float loss_dst
    }
```

---

## トラブルシューティング

### GPUが認識されない
```bash
docker-compose down
docker-compose up -d --build
docker-compose logs backend
```

### メモリ不足エラー
- バッチサイズを減らす（4または2）
- 解像度の低いモデルを使用

### ログインできない
- `.env`の`APP_PASSWORD`を確認
- バックエンドログを確認: `docker-compose logs backend`

---

## ライセンス

本プロジェクト自体は [MIT License](LICENSE) の下で公開されています。

### 使用ライブラリとライセンス

本プロジェクトは以下の素晴らしいオープンソースプロジェクトを使用しています。

#### バックエンド (Python)
- **[DeepFaceLab](https://github.com/iperov/DeepFaceLab)**: GPL-3.0 License
- **[InsightFace](https://github.com/deepinsight/insightface)**: MIT License
- **[FastAPI](https://fastapi.tiangolo.com/)**: MIT License
- **[SQLAlchemy](https://www.sqlalchemy.org/)**: MIT License
- **[OpenCV](https://opencv.org/)**: Apache License 2.0
- **[Celery](https://docs.celeryq.dev/)**: BSD License
- **[Redis](https://redis.io/)**: MIT License

#### フロントエンド
- **[React](https://react.dev/)**: MIT License
- **[Vite](https://vitejs.dev/)**: MIT License
- **[TailwindCSS](https://tailwindcss.com/)**: MIT License
- **[Axios](https://axios-http.com/)**: MIT License

各ライブラリの権利はそれぞれの作者に帰属します。詳細なライセンス条件については各プロジェクトのドキュメントを参照してください。
