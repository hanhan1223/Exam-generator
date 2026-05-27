<template>
  <div class="paper-builder">
    <el-card shadow="never">
      <template #header>
        <div class="card-header">
          <span class="card-title">AI 智能组卷</span>
        </div>
      </template>

      <el-form
        ref="formRef"
        :model="form"
        :rules="rules"
        label-width="100px"
        label-position="right"
        style="max-width: 720px"
      >
        <!-- Basic Info -->
        <el-divider content-position="left">基本信息</el-divider>

        <el-form-item label="学科" prop="subject_id">
          <el-select v-model="form.subject_id" placeholder="请选择学科" style="width: 100%">
            <el-option
              v-for="item in subjectOptions"
              :key="item.value"
              :label="item.label"
              :value="item.value"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="年级" prop="grade_id">
          <el-select v-model="form.grade_id" placeholder="请选择年级" style="width: 100%">
            <el-option
              v-for="item in gradeOptions"
              :key="item.value"
              :label="item.label"
              :value="item.value"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="试卷类型" prop="paper_type">
          <el-select v-model="form.paper_type" placeholder="请选择试卷类型" style="width: 100%">
            <el-option
              v-for="item in paperTypeOptions"
              :key="item.value"
              :label="item.label"
              :value="item.value"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="试卷标题">
          <el-input
            v-model="form.title"
            placeholder="留空则自动生成标题"
            maxlength="100"
            show-word-limit
          />
        </el-form-item>

        <el-form-item label="考试时长" prop="duration_min">
          <el-input-number
            v-model="form.duration_min"
            :min="10"
            :max="300"
            :step="5"
            controls-position="right"
          />
          <span class="form-suffix">分钟</span>
        </el-form-item>

        <el-form-item label="试卷格式" prop="format">
          <el-radio-group v-model="form.format">
            <el-radio-button value="A4">A4</el-radio-button>
            <el-radio-button value="B5">B5</el-radio-button>
            <el-radio-button value="16K">16K</el-radio-button>
          </el-radio-group>
        </el-form-item>

        <!-- Question Specs -->
        <el-divider content-position="left">题型配置</el-divider>

        <div
          v-for="(spec, index) in form.question_specs"
          :key="index"
          class="spec-row"
        >
          <el-row :gutter="12" align="middle">
            <el-col :span="7">
              <el-form-item
                :prop="`question_specs.${index}.question_type`"
                :rules="[{ required: true, message: '请选择题型', trigger: 'change' }]"
                label-width="0"
              >
                <el-select v-model="spec.question_type" placeholder="题型" style="width: 100%">
                  <el-option
                    v-for="item in questionTypeOptions"
                    :key="item.value"
                    :label="item.label"
                    :value="item.value"
                  />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="5">
              <el-form-item
                :prop="`question_specs.${index}.difficulty`"
                :rules="[{ required: true, message: '请选择难度', trigger: 'change' }]"
                label-width="0"
              >
                <el-select v-model="spec.difficulty" placeholder="难度" style="width: 100%">
                  <el-option
                    v-for="d in 5"
                    :key="d"
                    :label="`难度 ${d}`"
                    :value="d"
                  />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="4">
              <el-form-item
                :prop="`question_specs.${index}.count`"
                :rules="[{ required: true, message: '必填', trigger: 'blur' }]"
                label-width="0"
              >
                <el-input-number
                  v-model="spec.count"
                  :min="1"
                  :max="100"
                  controls-position="right"
                  placeholder="题数"
                  style="width: 100%"
                />
              </el-form-item>
            </el-col>
            <el-col :span="4">
              <el-form-item
                :prop="`question_specs.${index}.score_each`"
                :rules="[{ required: true, message: '必填', trigger: 'blur' }]"
                label-width="0"
              >
                <el-input-number
                  v-model="spec.score_each"
                  :min="0.5"
                  :max="100"
                  :step="0.5"
                  controls-position="right"
                  placeholder="分值"
                  style="width: 100%"
                />
              </el-form-item>
            </el-col>
            <el-col :span="2" class="spec-score">
              <span>{{ (spec.count || 0) * (spec.score_each || 0) }} 分</span>
            </el-col>
            <el-col :span="2">
              <el-button
                type="danger"
                :icon="Delete"
                circle
                size="small"
                :disabled="form.question_specs.length <= 1"
                @click="removeSpec(index)"
              />
            </el-col>
          </el-row>
        </div>

        <div class="spec-actions">
          <el-button type="primary" plain @click="addSpec">
            <el-icon><Plus /></el-icon>
            添加题型
          </el-button>
          <span class="total-score">
            总分：<strong>{{ totalScore }}</strong> 分
          </span>
        </div>

        <!-- Submit -->
        <el-divider />
        <el-form-item>
          <el-button
            type="primary"
            size="large"
            :loading="generating"
            @click="handleGenerate"
          >
            <el-icon v-if="!generating"><MagicStick /></el-icon>
            {{ generating ? '正在生成试卷...' : '生成试卷' }}
          </el-button>
        </el-form-item>
      </el-form>

      <!-- Success Result -->
      <el-result
        v-if="generatedPaperId"
        icon="success"
        title="试卷生成成功！"
        sub-title="您可以查看试卷详情或返回列表"
      >
        <template #extra>
          <el-button type="primary" @click="router.push(`/papers/${generatedPaperId}`)">
            查看试卷详情
          </el-button>
          <el-button @click="router.push('/papers')">返回试卷列表</el-button>
        </template>
      </el-result>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, computed } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { MagicStick, Plus, Delete } from '@element-plus/icons-vue'
import { generatePaper } from '../api'

const router = useRouter()
const formRef = ref(null)
const generating = ref(false)
const generatedPaperId = ref(null)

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

const questionTypeOptions = [
  { value: 'choice', label: '选择题' },
  { value: 'fill_blank', label: '填空题' },
  { value: 'true_false', label: '判断题' },
  { value: 'short_answer', label: '简答题' },
  { value: 'calculation', label: '计算题' },
  { value: 'application', label: '应用题' },
]

const form = reactive({
  subject_id: null,
  grade_id: null,
  paper_type: null,
  title: '',
  duration_min: 60,
  format: 'A4',
  question_specs: [
    { question_type: null, difficulty: null, count: 10, score_each: 2 },
  ],
})

const rules = {
  subject_id: [{ required: true, message: '请选择学科', trigger: 'change' }],
  grade_id: [{ required: true, message: '请选择年级', trigger: 'change' }],
  paper_type: [{ required: true, message: '请选择试卷类型', trigger: 'change' }],
  duration_min: [{ required: true, message: '请设置考试时长', trigger: 'blur' }],
  format: [{ required: true, message: '请选择试卷格式', trigger: 'change' }],
}

const totalScore = computed(() => {
  return form.question_specs.reduce((sum, spec) => {
    return sum + (spec.count || 0) * (spec.score_each || 0)
  }, 0)
})

function addSpec() {
  form.question_specs.push({
    question_type: null,
    difficulty: null,
    count: 5,
    score_each: 2,
  })
}

function removeSpec(index) {
  form.question_specs.splice(index, 1)
}

async function handleGenerate() {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  // Validate that all specs have question_type and difficulty filled
  const incomplete = form.question_specs.some(
    (s) => !s.question_type || !s.difficulty
  )
  if (incomplete) {
    ElMessage.warning('请完善所有题型配置')
    return
  }

  generating.value = true
  generatedPaperId.value = null

  try {
    const payload = {
      subject_id: form.subject_id,
      grade_id: form.grade_id,
      paper_type: form.paper_type,
      duration_min: form.duration_min,
      format: form.format,
      question_specs: form.question_specs.map((s) => ({
        question_type: s.question_type,
        difficulty: s.difficulty,
        count: s.count,
        score_each: s.score_each,
      })),
    }
    if (form.title.trim()) {
      payload.title = form.title.trim()
    }

    const res = await generatePaper(payload)
    const paperId = res.data.data?.id
    if (paperId) {
      generatedPaperId.value = paperId
      ElMessage.success('试卷生成成功')
    } else {
      ElMessage.success('试卷生成成功，请在列表中查看')
    }
  } catch (err) {
    ElMessage.error(err.response?.data?.message || '生成试卷失败，请重试')
  } finally {
    generating.value = false
  }
}
</script>

<style scoped>
.paper-builder {
  height: 100%;
}
.card-header {
  display: flex;
  align-items: center;
}
.card-title {
  font-size: 16px;
  font-weight: 600;
}
.form-suffix {
  margin-left: 8px;
  color: #909399;
  font-size: 14px;
}
.spec-row {
  background: #f5f7fa;
  border-radius: 6px;
  padding: 14px 14px 0 14px;
  margin-bottom: 12px;
}
.spec-score {
  text-align: center;
  color: #409eff;
  font-weight: 600;
  font-size: 14px;
}
.spec-actions {
  display: flex;
  align-items: center;
  gap: 24px;
  margin-top: 4px;
  margin-bottom: 8px;
}
.total-score {
  font-size: 15px;
  color: #606266;
}
.total-score strong {
  color: #409eff;
  font-size: 18px;
}
</style>
