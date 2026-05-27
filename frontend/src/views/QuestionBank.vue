<template>
  <div class="question-bank">
    <div class="page-header">
      <h2>题库管理</h2>
      <el-button type="primary" @click="router.push('/questions/create')">
        <el-icon><MagicStick /></el-icon>
        AI 出题
      </el-button>
    </div>

    <!-- 筛选栏 -->
    <el-card shadow="never" class="filter-card">
      <el-form :inline="true" :model="filters" class="filter-form">
        <el-form-item label="学科">
          <el-select
            v-model="filters.subject_id"
            placeholder="全部学科"
            clearable
            style="width: 130px"
            @change="handleSearch"
          >
            <el-option
              v-for="(label, id) in subjectMap"
              :key="id"
              :label="label"
              :value="Number(id)"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="年级">
          <el-select
            v-model="filters.grade_id"
            placeholder="全部年级"
            clearable
            style="width: 130px"
            @change="handleSearch"
          >
            <el-option
              v-for="(label, id) in gradeMap"
              :key="id"
              :label="label"
              :value="Number(id)"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="题型">
          <el-select
            v-model="filters.question_type"
            placeholder="全部题型"
            clearable
            style="width: 130px"
            @change="handleSearch"
          >
            <el-option
              v-for="(label, key) in typeMap"
              :key="key"
              :label="label"
              :value="key"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="难度">
          <el-select
            v-model="filters.difficulty"
            placeholder="全部难度"
            clearable
            style="width: 130px"
            @change="handleSearch"
          >
            <el-option
              v-for="(label, key) in difficultyMap"
              :key="key"
              :label="label"
              :value="Number(key)"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="关键词">
          <el-input
            v-model="filters.keyword"
            placeholder="搜索题目内容"
            clearable
            style="width: 200px"
            @keyup.enter="handleSearch"
            @clear="handleSearch"
          />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleSearch">
            <el-icon><Search /></el-icon>
            搜索
          </el-button>
          <el-button @click="handleReset">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 题目表格 -->
    <el-card shadow="never" class="table-card">
      <el-table
        v-loading="loading"
        :data="questions"
        stripe
        style="width: 100%"
        @row-click="handleRowClick"
        row-class-name="clickable-row"
      >
        <el-table-column prop="id" label="ID" width="70" align="center" />
        <el-table-column prop="content" label="题目内容" min-width="300" show-overflow-tooltip>
          <template #default="{ row }">
            <span class="content-text">{{ truncateContent(row.content, 60) }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="question_type" label="题型" width="100" align="center">
          <template #default="{ row }">
            <el-tag size="small" effect="plain">{{ typeMap[row.question_type] || row.question_type }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="difficulty" label="难度" width="90" align="center">
          <template #default="{ row }">
            <el-tag :type="difficultyTagType(row.difficulty)" size="small" effect="dark">
              {{ difficultyMap[row.difficulty] || '-' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="source" label="来源" width="100" align="center">
          <template #default="{ row }">
            <el-tag :type="row.source === 'ai' ? 'primary' : 'info'" size="small" effect="plain">
              {{ row.source === 'ai' ? 'AI 生成' : '手动录入' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="score_default" label="分值" width="80" align="center">
          <template #default="{ row }">
            {{ row.score_default ?? '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="170" align="center">
          <template #default="{ row }">
            {{ formatDate(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100" align="center" fixed="right">
          <template #default="{ row }">
            <el-button
              type="danger"
              link
              size="small"
              @click.stop="handleDelete(row)"
            >
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination-wrapper">
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.page_size"
          :total="pagination.total"
          :page-sizes="[10, 20, 50, 100]"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="fetchQuestions"
          @current-change="fetchQuestions"
        />
      </div>
    </el-card>

    <!-- 题目详情弹窗 -->
    <el-dialog
      v-model="detailVisible"
      title="题目详情"
      width="680px"
      destroy-on-close
    >
      <div v-if="detailQuestion" class="detail-content">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="ID">{{ detailQuestion.id }}</el-descriptions-item>
          <el-descriptions-item label="学科">{{ subjectMap[detailQuestion.subject_id] || '-' }}</el-descriptions-item>
          <el-descriptions-item label="年级">{{ gradeMap[detailQuestion.grade_id] || '-' }}</el-descriptions-item>
          <el-descriptions-item label="题型">{{ typeMap[detailQuestion.question_type] || '-' }}</el-descriptions-item>
          <el-descriptions-item label="难度">
            <el-tag :type="difficultyTagType(detailQuestion.difficulty)" size="small" effect="dark">
              {{ difficultyMap[detailQuestion.difficulty] || '-' }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="分值">{{ detailQuestion.score_default ?? '-' }}</el-descriptions-item>
          <el-descriptions-item label="来源" :span="2">
            <el-tag :type="detailQuestion.source === 'ai' ? 'primary' : 'info'" size="small">
              {{ detailQuestion.source === 'ai' ? 'AI 生成' : '手动录入' }}
            </el-tag>
          </el-descriptions-item>
        </el-descriptions>

        <div class="detail-section">
          <h4>题目内容</h4>
          <p class="detail-text">{{ detailQuestion.content }}</p>
        </div>

        <div v-if="parsedOptions(detailQuestion).length" class="detail-section">
          <h4>选项</h4>
          <div
            v-for="(opt, idx) in parsedOptions(detailQuestion)"
            :key="idx"
            class="option-item"
            :class="{ 'option-item--answer': isCorrectOption(detailQuestion, opt) }"
          >
            <span class="option-label">{{ getOptionLabel(idx) }}.</span>
            <span>{{ typeof opt === 'object' ? (opt.text || opt.content || JSON.stringify(opt)) : opt }}</span>
            <el-icon v-if="isCorrectOption(detailQuestion, opt)" class="option-check" color="#67c23a"><CircleCheck /></el-icon>
          </div>
        </div>

        <div class="detail-section">
          <h4>答案</h4>
          <p class="detail-text detail-text--answer">{{ detailQuestion.answer }}</p>
        </div>

        <div v-if="detailQuestion.explanation" class="detail-section">
          <h4>解析</h4>
          <p class="detail-text">{{ detailQuestion.explanation }}</p>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { MagicStick, Search, CircleCheck } from '@element-plus/icons-vue'
import { getQuestions, deleteQuestion } from '../api'

const router = useRouter()

const loading = ref(false)
const questions = ref([])
const detailVisible = ref(false)
const detailQuestion = ref(null)

const filters = reactive({
  subject_id: undefined,
  grade_id: undefined,
  question_type: undefined,
  difficulty: undefined,
  keyword: '',
})

const pagination = reactive({
  page: 1,
  page_size: 20,
  total: 0,
})

const subjectMap = {
  1: '数学',
  2: '语文',
  3: '英语',
  4: '科学',
}

const gradeMap = {
  1: '一年级',
  2: '二年级',
  3: '三年级',
  4: '四年级',
  5: '五年级',
  6: '六年级',
}

const typeMap = {
  choice: '选择题',
  fill_blank: '填空题',
  true_false: '判断题',
  short_answer: '简答题',
  calculation: '计算题',
  application: '应用题',
  reading: '阅读题',
  essay: '作文题',
}

const difficultyMap = {
  1: '基础',
  2: '较易',
  3: '中等',
  4: '较难',
  5: '拓展',
}

function difficultyTagType(level) {
  const map = { 1: 'success', 2: 'info', 3: 'warning', 4: 'danger', 5: 'danger' }
  return map[level] || 'info'
}

function truncateContent(text, len) {
  if (!text) return ''
  return text.length > len ? text.slice(0, len) + '...' : text
}

function formatDate(dateStr) {
  if (!dateStr) return '-'
  const d = new Date(dateStr)
  if (isNaN(d.getTime())) return dateStr
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}

function parsedOptions(question) {
  if (!question.options) return []
  try {
    const opts = typeof question.options === 'string' ? JSON.parse(question.options) : question.options
    return Array.isArray(opts) ? opts : []
  } catch {
    return []
  }
}

function getOptionLabel(idx) {
  return String.fromCharCode(65 + idx)
}

function isCorrectOption(question, opt) {
  if (!question.answer) return false
  const answer = String(question.answer).trim().toUpperCase()
  if (typeof opt === 'object') {
    const optVal = opt.label || opt.id || opt.key
    if (optVal && String(optVal).toUpperCase() === answer) return true
    if (opt.correct === true || opt.is_correct === true) return true
  }
  return false
}

async function fetchQuestions() {
  loading.value = true
  try {
    const params = {
      page: pagination.page,
      page_size: pagination.page_size,
    }
    if (filters.subject_id != null) params.subject_id = filters.subject_id
    if (filters.grade_id != null) params.grade_id = filters.grade_id
    if (filters.question_type) params.question_type = filters.question_type
    if (filters.difficulty != null) params.difficulty = filters.difficulty
    if (filters.keyword) params.keyword = filters.keyword

    const res = await getQuestions(params)
    if (res.data.success) {
      const d = res.data.data
      questions.value = d.items || []
      pagination.total = d.total || 0
    }
  } catch (e) {
    ElMessage.error('加载题目列表失败：' + (e.response?.data?.message || e.message))
  } finally {
    loading.value = false
  }
}

function handleSearch() {
  pagination.page = 1
  fetchQuestions()
}

function handleReset() {
  filters.subject_id = undefined
  filters.grade_id = undefined
  filters.question_type = undefined
  filters.difficulty = undefined
  filters.keyword = ''
  pagination.page = 1
  fetchQuestions()
}

function handleRowClick(row) {
  detailQuestion.value = row
  detailVisible.value = true
}

async function handleDelete(row) {
  try {
    await ElMessageBox.confirm(
      `确定要删除 ID 为 ${row.id} 的题目吗？此操作不可恢复。`,
      '确认删除',
      { confirmButtonText: '删除', cancelButtonText: '取消', type: 'warning' }
    )
    const res = await deleteQuestion(row.id)
    if (res.data.success) {
      ElMessage.success('删除成功')
      fetchQuestions()
    } else {
      ElMessage.error(res.data.message || '删除失败')
    }
  } catch (e) {
    if (e !== 'cancel') {
      ElMessage.error('删除失败：' + (e.response?.data?.message || e.message))
    }
  }
}

onMounted(fetchQuestions)
</script>

<style scoped>
.question-bank {
  max-width: 1200px;
  margin: 0 auto;
}

.page-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 20px;
}

.page-header h2 {
  font-size: 22px;
  font-weight: 600;
  color: #303133;
}

.filter-card {
  margin-bottom: 16px;
  border-radius: 8px;
}

.filter-form {
  display: flex;
  flex-wrap: wrap;
  gap: 0;
}

.filter-form .el-form-item {
  margin-bottom: 12px;
}

.table-card {
  border-radius: 8px;
}

:deep(.clickable-row) {
  cursor: pointer;
}

.content-text {
  font-size: 13px;
  color: #303133;
  line-height: 1.5;
}

.pagination-wrapper {
  display: flex;
  justify-content: flex-end;
  padding-top: 16px;
}

/* Detail dialog */
.detail-content {
  max-height: 65vh;
  overflow-y: auto;
}

.detail-section {
  margin-top: 20px;
}

.detail-section h4 {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 8px;
  padding-bottom: 6px;
  border-bottom: 1px solid #ebeef5;
}

.detail-text {
  font-size: 14px;
  color: #606266;
  line-height: 1.8;
  white-space: pre-wrap;
}

.detail-text--answer {
  color: #67c23a;
  font-weight: 500;
}

.option-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  margin-bottom: 4px;
  border-radius: 6px;
  font-size: 14px;
  color: #606266;
  background: #f5f7fa;
}

.option-item--answer {
  background: #f0f9eb;
  color: #67c23a;
  font-weight: 500;
}

.option-label {
  font-weight: 600;
  flex-shrink: 0;
}

.option-check {
  margin-left: auto;
}
</style>
