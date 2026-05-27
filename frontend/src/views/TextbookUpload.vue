<template>
  <div class="textbook-page">
    <div class="page-header">
      <h2>教材分析</h2>
      <p class="subtitle">上传教材 PDF，自动提取知识点并生成题目</p>
    </div>

    <!-- 上传区域 -->
    <el-card shadow="never" class="upload-card">
      <template #header>
        <div class="card-header">
          <span>上传教材</span>
        </div>
      </template>

      <el-form
        ref="formRef"
        :model="uploadForm"
        :rules="formRules"
        label-width="80px"
        class="upload-form"
      >
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="标题" prop="title">
              <el-input v-model="uploadForm.title" placeholder="请输入教材标题" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="学科" prop="subject">
              <el-select v-model="uploadForm.subject" placeholder="请选择学科" style="width: 100%">
                <el-option label="数学" value="数学" />
                <el-option label="语文" value="语文" />
                <el-option label="英语" value="英语" />
                <el-option label="科学" value="科学" />
                <el-option label="物理" value="物理" />
                <el-option label="化学" value="化学" />
                <el-option label="生物" value="生物" />
                <el-option label="历史" value="历史" />
                <el-option label="地理" value="地理" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="年级" prop="grade">
              <el-select v-model="uploadForm.grade" placeholder="请选择年级" style="width: 100%">
                <el-option label="一年级" value="一年级" />
                <el-option label="二年级" value="二年级" />
                <el-option label="三年级" value="三年级" />
                <el-option label="四年级" value="四年级" />
                <el-option label="五年级" value="五年级" />
                <el-option label="六年级" value="六年级" />
                <el-option label="七年级" value="七年级" />
                <el-option label="八年级" value="八年级" />
                <el-option label="九年级" value="九年级" />
                <el-option label="高一" value="高一" />
                <el-option label="高二" value="高二" />
                <el-option label="高三" value="高三" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="出版社">
              <el-input v-model="uploadForm.publisher" placeholder="请输入出版社（选填）" />
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item label="教材文件" prop="file">
          <el-upload
            ref="uploadRef"
            class="pdf-upload"
            drag
            :auto-upload="false"
            :limit="1"
            accept=".pdf"
            :on-change="handleFileChange"
            :on-exceed="handleExceed"
            :on-remove="handleFileRemove"
          >
            <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
            <div class="el-upload__text">
              将 PDF 文件拖到此处，或 <em>点击上传</em>
            </div>
            <template #tip>
              <div class="el-upload__tip">仅支持 PDF 格式文件</div>
            </template>
          </el-upload>
        </el-form-item>

        <el-form-item>
          <el-button type="primary" :loading="uploading" @click="handleUpload">
            <el-icon><Upload /></el-icon>
            上传教材
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 教材列表 -->
    <el-card shadow="never" class="list-card">
      <template #header>
        <div class="card-header">
          <span>已上传教材</span>
          <el-button text type="primary" @click="fetchTextbooks">
            <el-icon><Refresh /></el-icon>
            刷新
          </el-button>
        </div>
      </template>

      <div v-loading="listLoading">
        <el-empty v-if="!textbooks.length && !listLoading" description="暂无教材，请上传" />

        <div v-else class="textbook-grid">
          <el-card
            v-for="book in textbooks"
            :key="book.id"
            shadow="hover"
            class="textbook-item"
          >
            <div class="textbook-item__header">
              <div class="textbook-item__icon">
                <el-icon :size="32" color="#409eff"><Document /></el-icon>
              </div>
              <div class="textbook-item__info">
                <h4 class="textbook-item__title">{{ book.title }}</h4>
                <div class="textbook-item__meta">
                  <el-tag size="small" effect="plain">{{ book.subject }}</el-tag>
                  <el-tag size="small" effect="plain" type="info">{{ book.grade }}</el-tag>
                  <span v-if="book.publisher" class="textbook-item__publisher">{{ book.publisher }}</span>
                </div>
              </div>
            </div>

            <!-- 状态 -->
            <div class="textbook-item__status">
              <el-tag
                :type="statusTagType(book.status)"
                size="small"
                effect="dark"
              >
                {{ statusLabel(book.status) }}
              </el-tag>
              <span v-if="book.page_count" class="textbook-item__pages">
                {{ book.page_count }} 页
              </span>
            </div>

            <!-- 进度条 -->
            <div v-if="book.status === 'processing'" class="textbook-item__progress">
              <el-progress
                :percentage="book.progress ?? 0"
                :stroke-width="8"
                :format="(p) => p + '%'"
              />
            </div>

            <!-- 错误信息 -->
            <div v-if="book.status === 'failed' && book.error_message" class="textbook-item__error">
              <el-alert
                :title="book.error_message"
                type="error"
                :closable="false"
                show-icon
                :icon="WarningFilled"
              />
            </div>

            <!-- 操作按钮 -->
            <div class="textbook-item__actions">
              <el-button
                v-if="book.status === 'pending'"
                type="primary"
                size="small"
                :loading="processingIds.has(book.id)"
                @click="handleProcess(book)"
              >
                开始处理
              </el-button>
              <el-button
                v-if="book.status === 'done'"
                type="success"
                size="small"
                @click="handleGenerateQuestions(book)"
              >
                生成题目
              </el-button>
              <el-button
                type="danger"
                size="small"
                text
                @click="handleDelete(book)"
              >
                删除
              </el-button>
            </div>
          </el-card>
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, onBeforeUnmount } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { UploadFilled, Upload, Refresh, Document, WarningFilled } from '@element-plus/icons-vue'
import { uploadTextbook, getTextbooks, processTextbook, getTextbookProgress, deleteTextbook } from '../api'

const router = useRouter()

const formRef = ref(null)
const uploadRef = ref(null)
const uploading = ref(false)
const listLoading = ref(false)
const textbooks = ref([])
const processingIds = ref(new Set())
let progressTimer = null

const uploadForm = reactive({
  title: '',
  subject: '',
  grade: '',
  publisher: '',
  file: null,
})

const formRules = {
  title: [{ required: true, message: '请输入教材标题', trigger: 'blur' }],
  subject: [{ required: true, message: '请选择学科', trigger: 'change' }],
  grade: [{ required: true, message: '请选择年级', trigger: 'change' }],
  file: [{ required: true, message: '请上传 PDF 文件', trigger: 'change' }],
}

const statusMap = {
  pending: '待处理',
  processing: '处理中',
  done: '已完成',
  failed: '处理失败',
}

function statusLabel(status) {
  return statusMap[status] || status
}

function statusTagType(status) {
  const map = { pending: 'info', processing: 'warning', done: 'success', failed: 'danger' }
  return map[status] || 'info'
}

function handleFileChange(file) {
  uploadForm.file = file.raw
}

function handleExceed() {
  ElMessage.warning('只能上传一个文件，请先移除已选文件')
}

function handleFileRemove() {
  uploadForm.file = null
}

async function handleUpload() {
  try {
    await formRef.value.validate()
  } catch {
    return
  }

  uploading.value = true
  try {
    const formData = new FormData()
    formData.append('file', uploadForm.file)
    formData.append('title', uploadForm.title)
    formData.append('subject', uploadForm.subject)
    formData.append('grade', uploadForm.grade)
    if (uploadForm.publisher) {
      formData.append('publisher', uploadForm.publisher)
    }

    const res = await uploadTextbook(formData)
    if (res.data.success) {
      ElMessage.success('教材上传成功')
      resetForm()
      fetchTextbooks()
    } else {
      ElMessage.error(res.data.message || '上传失败')
    }
  } catch (e) {
    ElMessage.error('上传失败：' + (e.response?.data?.message || e.message))
  } finally {
    uploading.value = false
  }
}

function resetForm() {
  uploadForm.title = ''
  uploadForm.subject = ''
  uploadForm.grade = ''
  uploadForm.publisher = ''
  uploadForm.file = null
  if (uploadRef.value) {
    uploadRef.value.clearFiles()
  }
}

async function fetchTextbooks() {
  listLoading.value = true
  try {
    const res = await getTextbooks()
    if (res.data.success) {
      textbooks.value = res.data.data?.items || res.data.data || []
    }
  } catch (e) {
    ElMessage.error('加载教材列表失败：' + (e.response?.data?.message || e.message))
  } finally {
    listLoading.value = false
  }
}

async function handleProcess(book) {
  processingIds.value.add(book.id)
  try {
    const res = await processTextbook(book.id)
    if (res.data.success) {
      ElMessage.success('开始处理教材')
      book.status = 'processing'
      book.progress = 0
      startProgressPolling()
    } else {
      ElMessage.error(res.data.message || '处理请求失败')
    }
  } catch (e) {
    ElMessage.error('处理请求失败：' + (e.response?.data?.message || e.message))
  } finally {
    processingIds.value.delete(book.id)
  }
}

function startProgressPolling() {
  stopProgressPolling()
  progressTimer = setInterval(async () => {
    const processingBooks = textbooks.value.filter(b => b.status === 'processing')
    if (!processingBooks.length) {
      stopProgressPolling()
      return
    }

    for (const book of processingBooks) {
      try {
        const res = await getTextbookProgress(book.id)
        if (res.data.success) {
          const data = res.data.data
          book.progress = data.progress ?? 0
          if (data.status && data.status !== 'processing') {
            book.status = data.status
            if (data.page_count) book.page_count = data.page_count
            if (data.error_message) book.error_message = data.error_message
            if (data.status === 'done') {
              ElMessage.success(`《${book.title}》处理完成`)
            } else if (data.status === 'failed') {
              ElMessage.error(`《${book.title}》处理失败`)
            }
          }
        }
      } catch {
        // ignore per-book errors during polling
      }
    }
  }, 2000)
}

function stopProgressPolling() {
  if (progressTimer) {
    clearInterval(progressTimer)
    progressTimer = null
  }
}

function handleGenerateQuestions(book) {
  router.push({ path: '/questions/create', query: { textbook_id: book.id } })
}

async function handleDelete(book) {
  try {
    await ElMessageBox.confirm(
      `确定要删除教材《${book.title}》吗？此操作不可恢复。`,
      '确认删除',
      { confirmButtonText: '删除', cancelButtonText: '取消', type: 'warning' }
    )
    const res = await deleteTextbook(book.id)
    if (res.data.success) {
      ElMessage.success('删除成功')
      fetchTextbooks()
    } else {
      ElMessage.error(res.data.message || '删除失败')
    }
  } catch (e) {
    if (e !== 'cancel') {
      ElMessage.error('删除失败：' + (e.response?.data?.message || e.message))
    }
  }
}

onMounted(() => {
  fetchTextbooks()
})

onBeforeUnmount(() => {
  stopProgressPolling()
})
</script>

<style scoped>
.textbook-page {
  max-width: 1200px;
  margin: 0 auto;
}

.page-header {
  margin-bottom: 24px;
}

.page-header h2 {
  font-size: 22px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 4px;
}

.subtitle {
  font-size: 14px;
  color: #909399;
}

.upload-card {
  margin-bottom: 20px;
  border-radius: 8px;
}

.list-card {
  border-radius: 8px;
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.upload-form {
  max-width: 800px;
}

.pdf-upload {
  width: 100%;
}

.pdf-upload :deep(.el-upload-dragger) {
  width: 100%;
  padding: 30px 0;
}

.textbook-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(340px, 1fr));
  gap: 16px;
}

.textbook-item {
  border-radius: 8px;
  transition: transform 0.2s;
}

.textbook-item:hover {
  transform: translateY(-2px);
}

.textbook-item__header {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  margin-bottom: 12px;
}

.textbook-item__icon {
  flex-shrink: 0;
  width: 48px;
  height: 48px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #ecf5ff;
  border-radius: 8px;
}

.textbook-item__info {
  flex: 1;
  min-width: 0;
}

.textbook-item__title {
  font-size: 15px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 6px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.textbook-item__meta {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}

.textbook-item__publisher {
  font-size: 12px;
  color: #909399;
}

.textbook-item__status {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 10px;
}

.textbook-item__pages {
  font-size: 13px;
  color: #909399;
}

.textbook-item__progress {
  margin-bottom: 10px;
}

.textbook-item__error {
  margin-bottom: 10px;
}

.textbook-item__error :deep(.el-alert) {
  padding: 8px 12px;
}

.textbook-item__actions {
  display: flex;
  align-items: center;
  gap: 8px;
  padding-top: 10px;
  border-top: 1px solid #ebeef5;
}
</style>
