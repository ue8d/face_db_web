import { useState, useEffect, useCallback, useRef } from 'react'
import { personsApi, videosApi, dflApi } from '../services/api'
import './DeepFaceLab.css'

function DeepFaceLab() {
  const [persons, setPersons] = useState([])
  const [videos, setVideos] = useState([])
  const [jobs, setJobs] = useState([])
  const [models, setModels] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [success, setSuccess] = useState(null)
  
  // Form states
  const [selectedPersonExport, setSelectedPersonExport] = useState('')
  const [selectedVideoExtract, setSelectedVideoExtract] = useState('')
  const [selectedPersonExtract, setSelectedPersonExtract] = useState('')
  const [exporting, setExporting] = useState(false)
  const [extracting, setExtracting] = useState(false)
  
  // Model upload states
  const [modelName, setModelName] = useState('')
  const [modelDescription, setModelDescription] = useState('')
  const [modelType, setModelType] = useState('SAEHD')
  const [modelFile, setModelFile] = useState(null)
  const [uploading, setUploading] = useState(false)
  const [uploadProgress, setUploadProgress] = useState(0)
  const fileInputRef = useRef(null)
  
  // Training states
  const [trainingJobs, setTrainingJobs] = useState([])
  const [selectedModelTrain, setSelectedModelTrain] = useState('')
  const [selectedSrcPerson, setSelectedSrcPerson] = useState('')
  const [selectedDstPerson, setSelectedDstPerson] = useState('')
  const [batchSize, setBatchSize] = useState(8)
  const [targetIterations, setTargetIterations] = useState(10000)
  const [startingTraining, setStartingTraining] = useState(false)
  
  // New model creation states
  const [newModelName, setNewModelName] = useState('')
  const [newModelResolution, setNewModelResolution] = useState(224)
  const [newModelFaceType, setNewModelFaceType] = useState('wf')
  const [newModelArchitecture, setNewModelArchitecture] = useState('df')
  const [creatingModel, setCreatingModel] = useState(false)

  const loadData = useCallback(async () => {
    try {
      setLoading(true)
      const [personsRes, videosRes, jobsRes, modelsRes, trainingRes] = await Promise.all([
        personsApi.list(1, 100),
        videosApi.list(1, 100, 'completed'),
        dflApi.listJobs(),
        dflApi.listModels(),
        dflApi.listTrainingJobs(),
      ])
      setPersons(personsRes.data.items)
      setVideos(videosRes.data.items)
      setJobs(jobsRes.data.items)
      setModels(modelsRes.data.items)
      setTrainingJobs(trainingRes.data.items)
    } catch (err) {
      setError('データの読み込みに失敗しました')
      console.error(err)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    loadData()
  }, [loadData])

  // Poll for job updates
  useEffect(() => {
    const hasActiveJobs = jobs.some(
      (job) => job.status === 'queued' || job.status === 'processing'
    )
    
    if (hasActiveJobs) {
      const interval = setInterval(async () => {
        try {
          const res = await dflApi.listJobs()
          setJobs(res.data.items)
        } catch (err) {
          console.error('Failed to refresh jobs:', err)
        }
      }, 2000)
      
      return () => clearInterval(interval)
    }
  }, [jobs])

  // Poll for training job updates
  useEffect(() => {
    const hasActiveTraining = trainingJobs.some(
      (job) => job.status === 'queued' || job.status === 'running'
    )
    
    if (hasActiveTraining) {
      const interval = setInterval(async () => {
        try {
          const res = await dflApi.listTrainingJobs()
          setTrainingJobs(res.data.items)
        } catch (err) {
          console.error('Failed to refresh training jobs:', err)
        }
      }, 2000)
      
      return () => clearInterval(interval)
    }
  }, [trainingJobs])

  const handleExportPerson = async () => {
    if (!selectedPersonExport) {
      setError('人物を選択してください')
      return
    }

    try {
      setExporting(true)
      setError(null)
      const response = await dflApi.exportPersonFaces(selectedPersonExport)
      
      // Create download link
      const blob = new Blob([response.data], { type: 'application/zip' })
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `dfl_faceset_${selectedPersonExport}.zip`
      document.body.appendChild(a)
      a.click()
      window.URL.revokeObjectURL(url)
      document.body.removeChild(a)
      
      setSuccess('顔画像のエクスポートが完了しました')
      setTimeout(() => setSuccess(null), 3000)
    } catch (err) {
      setError(err.response?.data?.detail || 'エクスポートに失敗しました')
    } finally {
      setExporting(false)
    }
  }

  const handleStartExtraction = async () => {
    if (!selectedVideoExtract || !selectedPersonExtract) {
      setError('動画と人物を選択してください')
      return
    }

    try {
      setExtracting(true)
      setError(null)
      await dflApi.startExtraction(selectedVideoExtract, selectedPersonExtract)
      
      // Refresh jobs list
      const res = await dflApi.listJobs()
      setJobs(res.data.items)
      
      setSuccess('顔抽出ジョブを開始しました')
      setTimeout(() => setSuccess(null), 3000)
    } catch (err) {
      setError(err.response?.data?.detail || '顔抽出の開始に失敗しました')
    } finally {
      setExtracting(false)
    }
  }

  const handleDownloadJob = async (jobId) => {
    try {
      const response = await dflApi.downloadJob(jobId)
      
      const blob = new Blob([response.data], { type: 'application/zip' })
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `dfl_export_${jobId}.zip`
      document.body.appendChild(a)
      a.click()
      window.URL.revokeObjectURL(url)
      document.body.removeChild(a)
    } catch (err) {
      setError('ダウンロードに失敗しました')
    }
  }

  const handleDeleteJob = async (jobId) => {
    if (!confirm('このジョブを削除しますか？')) return
    
    try {
      await dflApi.deleteJob(jobId)
      setJobs(jobs.filter((j) => j.id !== jobId))
    } catch (err) {
      setError('ジョブの削除に失敗しました')
    }
  }

  // Model management handlers
  const handleUploadModel = async () => {
    if (!modelFile || !modelName) {
      setError('モデル名とファイルを指定してください')
      return
    }

    try {
      setUploading(true)
      setUploadProgress(0)
      setError(null)
      
      await dflApi.uploadModel(
        modelFile,
        modelName,
        modelDescription,
        modelType,
        (percent) => setUploadProgress(percent)
      )
      
      // Refresh models list
      const res = await dflApi.listModels()
      setModels(res.data.items)
      
      // Reset form
      setModelName('')
      setModelDescription('')
      setModelFile(null)
      if (fileInputRef.current) fileInputRef.current.value = ''
      
      setSuccess('モデルのアップロードが完了しました')
      setTimeout(() => setSuccess(null), 3000)
    } catch (err) {
      setError(err.response?.data?.detail || 'モデルのアップロードに失敗しました')
    } finally {
      setUploading(false)
      setUploadProgress(0)
    }
  }

  const handleDownloadModel = async (modelId, modelName) => {
    try {
      const response = await dflApi.downloadModel(modelId)
      
      const blob = new Blob([response.data], { type: 'application/zip' })
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `dfl_model_${modelName}.zip`
      document.body.appendChild(a)
      a.click()
      window.URL.revokeObjectURL(url)
      document.body.removeChild(a)
    } catch (err) {
      setError('ダウンロードに失敗しました')
    }
  }

  const handleDeleteModel = async (modelId) => {
    if (!confirm('このモデルを削除しますか？')) return
    
    try {
      await dflApi.deleteModel(modelId)
      setModels(models.filter((m) => m.id !== modelId))
      setSuccess('モデルを削除しました')
      setTimeout(() => setSuccess(null), 3000)
    } catch (err) {
      setError('モデルの削除に失敗しました')
    }
  }

  // Training handlers
  const handleStartTraining = async () => {
    if (!selectedModelTrain || !selectedSrcPerson || !selectedDstPerson) {
      setError('モデル、ソース人物、デスティネーション人物を選択してください')
      return
    }

    try {
      setStartingTraining(true)
      setError(null)
      
      await dflApi.startTraining(
        selectedModelTrain,
        selectedSrcPerson,
        selectedDstPerson,
        batchSize,
        targetIterations
      )
      
      // Refresh training jobs
      const res = await dflApi.listTrainingJobs()
      setTrainingJobs(res.data.items)
      
      setSuccess('学習ジョブを開始しました')
      setTimeout(() => setSuccess(null), 3000)
    } catch (err) {
      setError(err.response?.data?.detail || '学習の開始に失敗しました')
    } finally {
      setStartingTraining(false)
    }
  }

  const handleStopTraining = async (jobId) => {
    try {
      await dflApi.stopTraining(jobId)
      setSuccess('停止リクエストを送信しました')
      setTimeout(() => setSuccess(null), 3000)
    } catch (err) {
      setError('停止に失敗しました')
    }
  }

  const handleDeleteTrainingJob = async (jobId) => {
    if (!confirm('この学習ジョブを削除しますか？')) return
    
    try {
      await dflApi.deleteTrainingJob(jobId)
      setTrainingJobs(trainingJobs.filter((j) => j.id !== jobId))
      setSuccess('学習ジョブを削除しました')
      setTimeout(() => setSuccess(null), 3000)
    } catch (err) {
      setError('学習ジョブの削除に失敗しました')
    }
  }

  // New model creation handler
  const handleCreateModel = async () => {
    if (!newModelName.trim()) {
      setError('モデル名を入力してください')
      return
    }

    try {
      setCreatingModel(true)
      setError(null)
      
      await dflApi.createModel(
        newModelName,
        null,  // description
        'SAEHD',
        newModelResolution,
        newModelFaceType,
        newModelArchitecture
      )
      
      // Refresh models list
      const res = await dflApi.listModels()
      setModels(res.data.items)
      
      // Reset form
      setNewModelName('')
      setSuccess('新規モデルを作成しました')
      setTimeout(() => setSuccess(null), 3000)
    } catch (err) {
      setError(err.response?.data?.detail || '新規モデルの作成に失敗しました')
    } finally {
      setCreatingModel(false)
    }
  }

  const formatBytes = (bytes) => {
    if (bytes === 0) return '0 B'
    const k = 1024
    const sizes = ['B', 'KB', 'MB', 'GB']
    const i = Math.floor(Math.log(bytes) / Math.log(k))
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
  }

  const getStatusLabel = (status) => {
    switch (status) {
      case 'queued': return '待機中'
      case 'processing': return '処理中'
      case 'running': return '実行中'
      case 'completed': return '完了'
      case 'failed': return '失敗'
      case 'stopped': return '停止済み'
      default: return status
    }
  }

  if (loading) {
    return (
      <div className="deepfacelab-page">
        <div className="loading-container">
          <div className="spinner"></div>
        </div>
      </div>
    )
  }

  return (
    <div className="deepfacelab-page">
      <div className="page-header">
        <h1>🎭 DeepFaceLab</h1>
        <p>DeepFaceLab用のモデル管理と顔データセット作成</p>
      </div>

      {error && <div className="error-message">{error}</div>}
      {success && <div className="success-message">{success}</div>}

      {/* Model Management */}
      <div className="dfl-section">
        <h2><span className="icon">🧠</span> モデル管理</h2>
        <p className="section-description">
          学習済みモデルをアップロード・管理します（ZIPファイル）
        </p>
        
        <div className="model-upload-form">
          <div className="form-row">
            <div className="form-group">
              <label>モデル名 *</label>
              <input
                type="text"
                value={modelName}
                onChange={(e) => setModelName(e.target.value)}
                placeholder="例: SAEHD_pretrained"
              />
            </div>
            <div className="form-group">
              <label>モデルタイプ</label>
              <select value={modelType} onChange={(e) => setModelType(e.target.value)}>
                <option value="SAEHD">SAEHD</option>
                <option value="Quick96">Quick96</option>
                <option value="AMP">AMP</option>
                <option value="Other">その他</option>
              </select>
            </div>
          </div>
          
          <div className="form-group">
            <label>説明（任意）</label>
            <input
              type="text"
              value={modelDescription}
              onChange={(e) => setModelDescription(e.target.value)}
              placeholder="モデルの説明..."
            />
          </div>
          
          <div className="form-group">
            <label>モデルファイル (ZIP) *</label>
            <input
              type="file"
              ref={fileInputRef}
              accept=".zip"
              onChange={(e) => setModelFile(e.target.files[0])}
            />
          </div>
          
          {uploading && (
            <div className="progress-bar">
              <div className="progress-fill" style={{ width: `${uploadProgress}%` }}></div>
            </div>
          )}
          
          <button
            className="btn btn-primary"
            onClick={handleUploadModel}
            disabled={uploading || !modelName || !modelFile}
          >
            {uploading ? `アップロード中... ${uploadProgress}%` : 'アップロード'}
          </button>
        </div>
        
        {/* Create New Model Section */}
        <div className="upload-form" style={{ marginTop: '1.5rem', borderTop: '1px solid var(--border-color)', paddingTop: '1.5rem' }}>
          <h3>🆕 新規モデル作成（ゼロから学習）</h3>
          <p className="section-description">
            プリトレインモデルなしで、新しいSAEHDモデルを作成します。
          </p>
          
          <div className="form-group">
            <label>モデル名 *</label>
            <input
              type="text"
              value={newModelName}
              onChange={(e) => setNewModelName(e.target.value)}
              placeholder="例: MyFirstModel"
            />
          </div>
          
          <div className="form-grid" style={{ marginTop: '1rem' }}>
            <div className="form-group">
              <label>解像度</label>
              <select
                value={newModelResolution}
                onChange={(e) => setNewModelResolution(parseInt(e.target.value))}
              >
                <option value={64}>64px</option>
                <option value={128}>128px</option>
                <option value={224}>224px（推奨）</option>
                <option value={256}>256px</option>
                <option value={320}>320px</option>
                <option value={384}>384px</option>
                <option value={448}>448px</option>
                <option value={512}>512px</option>
              </select>
            </div>
            
            <div className="form-group">
              <label>顔タイプ</label>
              <select
                value={newModelFaceType}
                onChange={(e) => setNewModelFaceType(e.target.value)}
              >
                <option value="wf">whole face（全顔）</option>
                <option value="f">face（顔のみ）</option>
                <option value="head">head（頭全体）</option>
              </select>
            </div>
            
            <div className="form-group">
              <label>アーキテクチャ</label>
              <select
                value={newModelArchitecture}
                onChange={(e) => setNewModelArchitecture(e.target.value)}
              >
                <option value="df">DF（推奨）</option>
                <option value="liae">LIAE</option>
                <option value="df-ud">DF-UD</option>
                <option value="liae-ud">LIAE-UD</option>
              </select>
            </div>
          </div>
          
          <button
            className="btn btn-success"
            onClick={handleCreateModel}
            disabled={creatingModel || !newModelName.trim()}
            style={{ marginTop: '1rem' }}
          >
            {creatingModel ? '作成中...' : '新規モデル作成'}
          </button>
        </div>
        
        {/* Models List */}
        <div className="models-list">
          <h3>アップロード済みモデル</h3>
          
          {models.length === 0 ? (
            <div className="jobs-empty">まだモデルがありません</div>
          ) : (
            models.map((model) => (
              <div key={model.id} className="job-card">
                <div className="job-info">
                  <div className="job-title">{model.name}</div>
                  <div className="job-meta">
                    <span className="job-status completed">{model.model_type}</span>
                    <span>{model.file_count}ファイル</span>
                    <span>{formatBytes(model.total_size_bytes)}</span>
                    {model.description && <span>{model.description}</span>}
                  </div>
                </div>
                <div className="job-actions">
                  <button
                    className="btn btn-primary"
                    onClick={() => handleDownloadModel(model.id, model.name)}
                  >
                    ダウンロード
                  </button>
                  <button
                    className="btn btn-secondary"
                    onClick={() => handleDeleteModel(model.id)}
                  >
                    削除
                  </button>
                </div>
              </div>
            ))
          )}
        </div>
      </div>

      {/* Training Section */}
      <div className="dfl-section">
        <h2><span className="icon">🏋️</span> モデル学習</h2>
        <p className="section-description">
          アップロードしたモデルで追加学習を行います
        </p>
        
        <div className="form-grid">
          <div className="form-group">
            <label>使用モデル *</label>
            <select
              value={selectedModelTrain}
              onChange={(e) => setSelectedModelTrain(e.target.value)}
            >
              <option value="">-- 選択してください --</option>
              {models.map((model) => (
                <option key={model.id} value={model.id}>
                  {model.name} ({model.model_type})
                </option>
              ))}
            </select>
          </div>
          
          <div className="form-group">
            <label>ソース人物 (置き換える顔) *</label>
            <select
              value={selectedSrcPerson}
              onChange={(e) => setSelectedSrcPerson(e.target.value)}
            >
              <option value="">-- 選択してください --</option>
              {persons.filter(p => p.aligned_face_count > 0).map((person) => (
                <option key={person.id} value={person.id}>
                  {person.name} ({person.aligned_face_count}枚)
                </option>
              ))}
            </select>
          </div>
          
          <div className="form-group">
            <label>デスト人物 (置き換え先) *</label>
            <select
              value={selectedDstPerson}
              onChange={(e) => setSelectedDstPerson(e.target.value)}
            >
              <option value="">-- 選択してください --</option>
              {persons.filter(p => p.aligned_face_count > 0).map((person) => (
                <option key={person.id} value={person.id}>
                  {person.name} ({person.aligned_face_count}枚)
                </option>
              ))}
            </select>
          </div>
          
          <div className="form-group">
            <label>バッチサイズ</label>
            <input
              type="number"
              value={batchSize}
              onChange={(e) => setBatchSize(parseInt(e.target.value) || 8)}
              min="1"
              max="32"
            />
          </div>
          
          <div className="form-group">
            <label>目標イテレーション</label>
            <input
              type="number"
              value={targetIterations}
              onChange={(e) => setTargetIterations(parseInt(e.target.value) || 10000)}
              min="1000"
              step="1000"
            />
          </div>
          
          <button
            className="btn btn-primary"
            onClick={handleStartTraining}
            disabled={startingTraining || !selectedModelTrain || !selectedSrcPerson || !selectedDstPerson}
          >
            {startingTraining ? '開始中...' : '学習開始'}
          </button>
        </div>

        {/* Training Jobs List */}
        <div className="jobs-list">
          <h3>学習ジョブ一覧</h3>
          
          {trainingJobs.length === 0 ? (
            <div className="jobs-empty">まだ学習ジョブがありません</div>
          ) : (
            trainingJobs.map((job) => (
              <div key={job.id} className="job-card">
                <div className="job-info">
                  <div className="job-title">
                    {job.model_name || `Model ${job.model_id}`}: {job.src_person_name} → {job.dst_person_name}
                  </div>
                  <div className="job-meta">
                    <span className={`job-status ${job.status}`}>
                      {getStatusLabel(job.status)}
                    </span>
                    <span>{job.current_iteration.toLocaleString()} / {job.target_iterations.toLocaleString()} iter</span>
                    {job.loss_src && (
                      <span>Loss: {job.loss_src.toFixed(4)} / {job.loss_dst?.toFixed(4)}</span>
                    )}
                    {job.error_message && (
                      <span style={{ color: '#ef4444' }}>{job.error_message}</span>
                    )}
                  </div>
                  {(job.status === 'running' || job.status === 'queued') && (
                    <div className="progress-bar">
                      <div
                        className="progress-fill"
                        style={{ width: `${job.progress_percent}%` }}
                      ></div>
                    </div>
                  )}
                </div>
                
                <div className="job-actions">
                  {job.status === 'running' && (
                    <button
                      className="btn btn-secondary"
                      onClick={() => handleStopTraining(job.id)}
                    >
                      停止
                    </button>
                  )}
                  <button
                    className="btn btn-secondary"
                    onClick={() => handleDeleteTrainingJob(job.id)}
                    disabled={job.status === 'running'}
                  >
                    削除
                  </button>
                </div>
              </div>
            ))
          )}
        </div>
      </div>

      {/* Export Existing Faces */}
      <div className="dfl-section">
        <h2><span className="icon">📤</span> 顔画像エクスポート</h2>
        <p className="section-description">
          登録済みの人物から顔画像をZIPファイルでダウンロードします
        </p>
        
        <div className="export-section">
          <div className="form-group">
            <label>人物を選択</label>
            <select
              value={selectedPersonExport}
              onChange={(e) => setSelectedPersonExport(e.target.value)}
            >
              <option value="">-- 選択してください --</option>
              {persons.map((person) => (
                <option key={person.id} value={person.id}>
                  {person.name} ({person.aligned_face_count}枚)
                </option>
              ))}
            </select>
          </div>
          
          <button
            className="btn btn-primary"
            onClick={handleExportPerson}
            disabled={exporting || !selectedPersonExport}
          >
            {exporting ? '処理中...' : 'エクスポート'}
          </button>
        </div>
      </div>

      {/* Extract from Video */}
      <div className="dfl-section">
        <h2><span className="icon">🎬</span> 動画から顔抽出</h2>
        <p className="section-description">
          動画から指定した人物の顔を抽出してデータセットを作成します（512x512）
        </p>
        
        <div className="form-grid">
          <div className="form-group">
            <label>動画を選択</label>
            <select
              value={selectedVideoExtract}
              onChange={(e) => setSelectedVideoExtract(e.target.value)}
            >
              <option value="">-- 選択してください --</option>
              {videos.map((video) => (
                <option key={video.id} value={video.id}>
                  {video.original_name}
                </option>
              ))}
            </select>
          </div>
          
          <div className="form-group">
            <label>人物を選択</label>
            <select
              value={selectedPersonExtract}
              onChange={(e) => setSelectedPersonExtract(e.target.value)}
            >
              <option value="">-- 選択してください --</option>
              {persons.filter(p => p.aligned_face_count > 0).map((person) => (
                <option key={person.id} value={person.id}>
                  {person.name}
                </option>
              ))}
            </select>
          </div>
          
          <button
            className="btn btn-primary"
            onClick={handleStartExtraction}
            disabled={extracting || !selectedVideoExtract || !selectedPersonExtract}
          >
            {extracting ? '開始中...' : '抽出開始'}
          </button>
        </div>

        {/* Jobs List */}
        <div className="jobs-list">
          <h3>抽出ジョブ一覧</h3>
          
          {jobs.length === 0 ? (
            <div className="jobs-empty">まだジョブがありません</div>
          ) : (
            jobs.map((job) => (
              <div key={job.id} className="job-card">
                <div className="job-info">
                  <div className="job-title">
                    {job.person_name || `Person ${job.person_id}`} - {job.video_name || `Video ${job.video_id}`}
                  </div>
                  <div className="job-meta">
                    <span className={`job-status ${job.status}`}>
                      {getStatusLabel(job.status)}
                    </span>
                    {job.face_count > 0 && (
                      <span>{job.face_count}枚の顔を抽出</span>
                    )}
                    {job.error_message && (
                      <span style={{ color: '#ef4444' }}>{job.error_message}</span>
                    )}
                  </div>
                  {(job.status === 'processing' || job.status === 'queued') && (
                    <div className="progress-bar">
                      <div
                        className="progress-fill"
                        style={{ width: `${job.progress_percent}%` }}
                      ></div>
                    </div>
                  )}
                </div>
                
                <div className="job-actions">
                  {job.status === 'completed' && (
                    <button
                      className="btn btn-primary"
                      onClick={() => handleDownloadJob(job.id)}
                    >
                      ダウンロード
                    </button>
                  )}
                  <button
                    className="btn btn-secondary"
                    onClick={() => handleDeleteJob(job.id)}
                    disabled={job.status === 'processing'}
                  >
                    削除
                  </button>
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  )
}

export default DeepFaceLab
