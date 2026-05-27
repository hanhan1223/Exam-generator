<template>
  <div class="paper-list">
    <el-card shadow="never">
      <template #header>
        <div class="card-header">
          <span class="card-title">试卷列表</span>
          <el-button type="primary" @click="router.push('/papers/build')">
            <el-icon><MagicStick /></el-icon>
            AI 组卷
          </el-button>
        </div>
      </template>

      <!-- Filters -->
      <el-form :inline="true" class="filter-form">
        <el-form-item label="学科">
          <el-select
            v-model="filters.subject_id"
            placeholder="全部学科"
            clearable
            style="width: 130px"
            @change="handleSearch"
          >
            <el-option
              v-for="item in subjectOptions"
              :key="item.value"
              :label="item.label"
              :value="item.value"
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
              v-for="item in gradeOptions"
              :key="item.value"
              :label="item.label"
              :value="item.value"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="试卷类型">
          <el-select
            v-model="filters.paper_type"
            placeholder="全部类型"
            clearable
            style="width: 130px"
            @change="handleSearch"
          >
            <el-option
              v-for="item in paperTypeOptions"
              :key="item.value"
              :label="item.label"
              :value="item.value"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-select
            v-model="filters.status"
            placeholder="全部状态"
            clearable
            style="width: 130px"
            @change="handleSearch"
          >
            <el-option label="草稿" value="draft" />
            <el-option label="定稿" value="final" />
            <el-option label="已归档" value="archived" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-input
            v-model="filters.keyword"
            placeholder="搜索试卷标题"
            clearable
            style="width: 200px"
            @keyup.enter="handleSearch"
            @clear="handleSearch"
          >
            <template #prefix>
              <el-icon><Search /></el-icon>
            </template>
          </el-input>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleSearch">查询</el-button>
          <el-button @click="handleReset">重置</el-button>
        </el-form-item>
      </el-form>

      <!-- Table -->
      <el-table
        v-loading="loading"
        :data="tableData"
        border
        stripe
        style="width: 100%"
      >
        <el-table-column prop="id" label="ID" width="70" align="center" />
        <el-table-column prop="title" label="试卷标题" min-width="200" show-overflow-tooltip />
        <el-table-column label="学科" width="90" align="center">
          <template #default="{ row }">
            {{ getSubjectLabel(row.subject_id) }}
          </template>
        </el-table-column>
        <el-table-column label="年级" width="90" align="center">
          <template #default="{ row }">
            {{ getGradeLabel(row.grade_id) }}
          </template>
        </el-table-column>
        <el-table-column label="试卷类型" width="100" align="center">
          <template #default="{ row }">
            {{ getPaperTypeLabel(row.paper_type) }}
          </template>
        </el-table-column>
        <el-table-column prop="total_score" label="总分" width="80" align="center" />
        <el-table-column prop="question_count" label="题数" width="70" align="center" />
        <el-table-column label="状态" width="90" align="center">
          <template #default="{ row }">
            <el-tag :type="statusTagType(row.status)" size="small">
              {{ getStatusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="创建时间" width="170" align="center">
          <template #default="{ row }">
            {{ formatTime(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200" align="center" fixed="right">
          <template #default="{ row }">
            <el-button
              type="primary"
              link
              size="small"
              @click="router.push(`/papers/${row.id}`)"
            >
              查看
            </el-button>
            <el-dropdown trigger="click" @command="(cmd) => handleExport(row.id, cmd)">
              <el-button type="success" link size="small">
                导出<el-icon class="el-icon--right"><ArrowDown /></el-icon>
              </el-button>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item command="docx">导出 DOCX</el-dropdown-item>
                  <el-dropdown-item command="pdf">导出 PDF</el-dropdown-item>
                  <el-dropdown-item command="markdown">导出 Markdown</el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
            <el-popconfirm
              title="确定删除该试卷吗？"
              confirm-button-text="确定"
              cancel-button-text="取消"
              @confirm="handleDelete(row.id)"
            >
              <template #reference>
                <el-button type="danger" link size="small">删除</el-button>
              </template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>

      <!-- Pagination -->
      <div class="pagination-wrap">
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.page_size"
          :total="pagination.total"
          :page-sizes="[10, 20, 50]"
          layout="total, sizes, prev, pager, next, jumper"
          background
          @size-change="fetchData"
          @current-change="fetchData"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { MagicStick, Search, ArrowDown } from '@element-plus/icons-vue'
import { getPapers, deletePaper, exportPaper } from '../api'

const router = useRouter()

const loading = ref(false)
const tableData = ref([])

const subjectOptions = [
  { value: 1, label: '数学' },
  { value: 2, label: '语文' },
  { value: 3, label: '英语' },
  { value: 4, label: '科学' },
]

const gradeOptions = Array.from({ length: 6 }, (_, i) => ({
  value: i + 1,
  label: `${i + 1} 年级`,
}))

const paperTypeOptions = [
  { value: 'unit_test', label: '单元测试' },
  { value: 'midterm', label: '期中考试' },
  { value: 'final', label: '期末考试' },
  { value: 'quiz', label: '小测验' },
  { value: 'practice', label: '练习卷' },
]

const filters = reactive({
  subject_id: null,
  grade_id: null,
  paper_type: null,
  status: null,
  keyword: '',
})

const pagination = reactive({
  page: 1,
  page_size: 10,
  total: 0,
})

function getSubjectLabel(id) {
  return subjectOptions.find((o) => o.value === id)?.label ?? '-'
}

function getGradeLabel(id) {
  return gradeOptions.find((o) => o.value === id)?.label ?? '-'
}

function getPaperTypeLabel(val) {
  return paperTypeOptions.find((o) => o.value === val)?.label ?? '-'
}

function getStatusLabel(status) {
  const map = { draft: '草稿', final: '定稿', archived: '已归档' }
  return map[status] ?? status
}

function statusTagType(status) {
  const map = { draft: 'info', final: 'success', archived: 'warning' }
  return map[status] ?? 'info'
}

function formatTime(timeStr) {
  if (!timeStr) return '-'
  const d = new Date(timeStr)
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}

async function fetchData() {
  loading.value = true
  try {
    const params = {
      page: pagination.page,
      page_size: pagination.page_size,
    }
    if (filters.subject_id) params.subject_id = filters.subject_id
    if (filters.grade_id) params.grade_id = filters.grade_id
    if (filters.paper_type) params.paper_type = filters.paper_type
    if (filters.status) params.status = filters.status
    if (filters.keyword.trim()) params.keyword = filters.keyword.trim()

    const res = await getPapers(params)
    const data = res.data.data
    tableData.value = data.items || []
    pagination.total = data.total || 0
  } catch (err) {
    ElMessage.error(err.response?.data?.message || '获取试卷列表失败')
  } finally {
    loading.value = false
  }
}

function handleSearch() {
  pagination.page = 1
  fetchData()
}

function handleReset() {
  filters.subject_id = null
  filters.grade_id = null
  filters.paper_type = null
  filters.status = null
  filters.keyword = ''
  pagination.page = 1
  fetchData()
}

async function handleExport(paperId, format) {
  try {
    const res = await exportPaper(paperId, format)
    const blob = new Blob([res.data])
    const url = window.URL.createObjectURL(blob)
    const a = document.createElement('a')
    const ext = format === 'markdown' ? 'md' : format
    a.href = url
    a.download = `试卷_${paperId}.${ext}`
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    window.URL.revokeObjectURL(url)
    ElMessage.success('导出成功')
  } catch (err) {
    ElMessage.error(err.response?.data?.message || '导出失败')
  }
}

async function handleDelete(id) {
  try {
    await deletePaper(id)
    ElMessage.success('删除成功')
    fetchData()
  } catch (err) {
    ElMessage.error(err.response?.data?.message || '删除失败')
  }
}

onMounted(() => {
  fetchData()
})
</script>

<style scoped>
.paper-list {
  height: 100%;
}
.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.card-title {
  font-size: 16px;
  font-weight: 600;
}
.filter-form {
  margin-bottom: 10px;
}
.pagination-wrap {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}
</style>
