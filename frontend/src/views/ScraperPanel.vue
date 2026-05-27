<template>
  <div class="scraper-page">
    <div class="page-header">
      <h2>题目爬取</h2>
      <p class="subtitle">管理爬取来源，从网上抓取试题并导入题库</p>
    </div>

    <!-- 来源管理 -->
    <el-card shadow="never" class="sources-card">
      <template #header>
        <div class="card-header">
          <span>爬取来源</span>
          <el-button type="primary" size="small" @click="showAddDialog">
            <el-icon><Plus /></el-icon>
            添加来源
          </el-button>
        </div>
      </template>

      <div v-loading="sourcesLoading">
        <el-empty v-if="!sources.length && !sourcesLoading" description="暂无爬取来源，请添加" />

        <el-table v-else :data="sources" stripe style="width: 100%">
          <el-table-column prop="id" label="ID" width="70" align="center" />
          <el-table-column prop="name" label="来源名称" min-width="150" />
          <el-table-column prop="base_url" label="基础 URL" min-width="250" show-overflow-tooltip />
          <el-table-column prop="spider_class" label="爬虫类" width="150" />
          <el-table-column prop="status" label="状态" width="100" align="center">
            <template #default="{ row }">
              <el-tag
                :type="row.status === 'active' ? 'success' : 'info'"
                size="small"
                effect="dark"
              >
                {{ row.status === 'active' ? '启用' : '停用' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="120" align="center" fixed="right">
            <template #default="{ row }">
              <el-button
                type="primary"
                link
                size="small"
                :loading="startingSourceIds.has(row.id)"
                @click="handleStartScrape(row)"
              >
                开始爬取
              </el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </el-card>

    <!-- 任务列表 -->
    <el-card shadow="never" class="jobs-card">
      <template #header>
        <div class="card-header">
          <span>爬取任务</span>
          <el-button text type="primary" @click="fetchJobs">
            <el-icon><Refresh /></el-icon>
            刷新
          </el-button>
        </div>
      </template>

      <div v-loading="jobsLoading">
        <el-empty v-if="!jobs.length && !jobsLoading" description="暂无爬取任务" />

        <el-table v-else :data="jobs" stripe style="width: 100%">
          <el-table-column prop="id" label="ID" width="70" align="center" />
          <el-table-column prop="source_name" label="来源" min-width="140">
            <template #default="{ row }">
              {{ row.source_name || getSourceName(row.source_id) }}
            </template>
          </el-table-column>
          <el-table-column prop="status" label="状态" width="110" align="center">
            <template #default="{ row }">
              <el-tag :type="jobTagType(row.status)" size="small" effect="dark">
                {{ jobStatusLabel(row.status) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="题目统计" width="160" align="center">
            <template #default="{ row }">
              <span v-if="row.questions_found != null">
                发现 <strong>{{ row.questions_found }}</strong> / 保存 <strong>{{ row.questions_saved ?? 0 }}</strong>
              </span>
              <span v-else class="text-muted">-</span>
            </template>
          </el-table-column>
          <el-table-column prop="created_at" label="创建时间" width="170" align="center">
            <template #default="{ row }">
              {{ formatDate(row.created_at) }}
            </template>
          </el-table-column>
          <el-table-column prop="finished_at" label="完成时间" width="170" align="center">
            <template #default="{ row }">
              {{ row.finished_at ? formatDate(row.finished_at) : '-' }}
            </template>
          </el-table-column>
        </el-table>
      </div>

      <!-- 失败任务错误信息 -->
      <div v-if="failedJobs.length" class="failed-section">
        <el-divider content-position="left">失败任务详情</el-divider>
        <el-alert
          v-for="job in failedJobs"
          :key="job.id"
          :title="`任务 #${job.id} 失败`"
          :description="job.error_message || '未知错误'"
          type="error"
          show-icon
          :closable="false"
          class="failed-alert"
        />
      </div>
    </el-card>

    <!-- 添加来源弹窗 -->
    <el-dialog
      v-model="addDialogVisible"
      title="添加爬取来源"
      width="500px"
      destroy-on-close
    >
      <el-form
        ref="addFormRef"
        :model="addForm"
        :rules="addFormRules"
        label-width="100px"
      >
        <el-form-item label="来源名称" prop="name">
          <el-input v-model="addForm.name" placeholder="例如：小学数学题库" />
        </el-form-item>
        <el-form-item label="基础 URL" prop="base_url">
          <el-input v-model="addForm.base_url" placeholder="例如：https://example.com" />
        </el-form-item>
        <el-form-item label="爬虫类" prop="spider_class">
          <el-input v-model="addForm.spider_class" placeholder="例如：MathSpider" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="addDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="addSubmitting" @click="handleAddSource">
          确定
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onBeforeUnmount } from 'vue'
import { ElMessage } from 'element-plus'
import { Plus, Refresh } from '@element-plus/icons-vue'
import { getScrapeSources, createScrapeSource, startScrapeJob, getScrapeJobs } from '../api'

const sourcesLoading = ref(false)
const jobsLoading = ref(false)
const sources = ref([])
const jobs = ref([])
const startingSourceIds = ref(new Set())
const addDialogVisible = ref(false)
const addSubmitting = ref(false)
const addFormRef = ref(null)
let refreshTimer = null

const addForm = reactive({
  name: '',
  base_url: '',
  spider_class: '',
})

const addFormRules = {
  name: [{ required: true, message: '请输入来源名称', trigger: 'blur' }],
  base_url: [
    { required: true, message: '请输入基础 URL', trigger: 'blur' },
    { type: 'url', message: '请输入有效的 URL', trigger: 'blur' },
  ],
  spider_class: [{ required: true, message: '请输入爬虫类名', trigger: 'blur' }],
}

const jobStatusMap = {
  pending: '等待中',
  running: '运行中',
  completed: '已完成',
  failed: '失败',
}

function jobStatusLabel(status) {
  return jobStatusMap[status] || status
}

function jobTagType(status) {
  const map = { pending: 'info', running: 'warning', completed: 'success', failed: 'danger' }
  return map[status] || 'info'
}

const failedJobs = computed(() => jobs.value.filter(j => j.status === 'failed'))

function getSourceName(sourceId) {
  const src = sources.value.find(s => s.id === sourceId)
  return src ? src.name : `来源 #${sourceId}`
}

function formatDate(dateStr) {
  if (!dateStr) return '-'
  const d = new Date(dateStr)
  if (isNaN(d.getTime())) return dateStr
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}

function showAddDialog() {
  addForm.name = ''
  addForm.base_url = ''
  addForm.spider_class = ''
  addDialogVisible.value = true
}

async function fetchSources() {
  sourcesLoading.value = true
  try {
    const res = await getScrapeSources()
    if (res.data.success) {
      sources.value = res.data.data?.items || res.data.data || []
    }
  } catch (e) {
    ElMessage.error('加载来源列表失败：' + (e.response?.data?.message || e.message))
  } finally {
    sourcesLoading.value = false
  }
}

async function fetchJobs() {
  jobsLoading.value = true
  try {
    const res = await getScrapeJobs()
    if (res.data.success) {
      jobs.value = res.data.data?.items || res.data.data || []
    }
  } catch (e) {
    ElMessage.error('加载任务列表失败：' + (e.response?.data?.message || e.message))
  } finally {
    jobsLoading.value = false
  }
}

async function handleAddSource() {
  try {
    await addFormRef.value.validate()
  } catch {
    return
  }

  addSubmitting.value = true
  try {
    const res = await createScrapeSource({ ...addForm })
    if (res.data.success) {
      ElMessage.success('添加成功')
      addDialogVisible.value = false
      fetchSources()
    } else {
      ElMessage.error(res.data.message || '添加失败')
    }
  } catch (e) {
    ElMessage.error('添加失败：' + (e.response?.data?.message || e.message))
  } finally {
    addSubmitting.value = false
  }
}

async function handleStartScrape(source) {
  startingSourceIds.value.add(source.id)
  try {
    const res = await startScrapeJob(source.id)
    if (res.data.success) {
      ElMessage.success(`已启动爬取任务：${source.name}`)
      fetchJobs()
      startAutoRefresh()
    } else {
      ElMessage.error(res.data.message || '启动爬取失败')
    }
  } catch (e) {
    ElMessage.error('启动爬取失败：' + (e.response?.data?.message || e.message))
  } finally {
    startingSourceIds.value.delete(source.id)
  }
}

function hasRunningJobs() {
  return jobs.value.some(j => j.status === 'running' || j.status === 'pending')
}

function startAutoRefresh() {
  stopAutoRefresh()
  refreshTimer = setInterval(() => {
    if (hasRunningJobs()) {
      fetchJobs()
    } else {
      stopAutoRefresh()
    }
  }, 5000)
}

function stopAutoRefresh() {
  if (refreshTimer) {
    clearInterval(refreshTimer)
    refreshTimer = null
  }
}

onMounted(() => {
  fetchSources()
  fetchJobs().then(() => {
    if (hasRunningJobs()) {
      startAutoRefresh()
    }
  })
})

onBeforeUnmount(() => {
  stopAutoRefresh()
})
</script>

<style scoped>
.scraper-page {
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

.sources-card {
  margin-bottom: 20px;
  border-radius: 8px;
}

.jobs-card {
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

.text-muted {
  color: #c0c4cc;
}

.failed-section {
  margin-top: 20px;
}

.failed-alert {
  margin-bottom: 10px;
}
</style>
