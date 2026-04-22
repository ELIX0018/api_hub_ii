<template>
  <div class="config-page">
    <el-card class="form-card" shadow="hover">
      <template #header>
        <div class="card-header">
          <el-icon size="24"><Key /></el-icon>
          <span>API配置管理</span>
        </div>
      </template>

      <el-form
        ref="configFormRef"
        :model="configForm"
        :rules="formRules"
        label-width="120px"
        class="config-form"
      >
        <el-form-item label="模型供应商" prop="provider">
          <el-select
            v-model="configForm.provider"
            placeholder="请选择模型供应商"
            style="width: 100%"
            @change="handleProviderChange"
          >
            <el-option
              v-for="provider in providers"
              :key="provider.name"
              :label="provider.display_name"
              :value="provider.name"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="API地址" prop="baseUrl">
          <el-input
            v-model="configForm.baseUrl"
            placeholder="请输入API基础地址，如：https://api.openai.com/v1"
            size="large"
          >
            <template #prefix>
              <el-icon><Link /></el-icon>
            </template>
          </el-input>
          <div class="form-hint">
            请填写包含 /v1 的完整地址
          </div>
        </el-form-item>

        <el-form-item label="API密钥" prop="apiKey">
          <el-input
            v-model="configForm.apiKey"
            type="password"
            placeholder="请输入API密钥，如：sk-xxxxxxxxxx"
            size="large"
            show-password
          >
            <template #prefix>
              <el-icon><Lock /></el-icon>
            </template>
          </el-input>
        </el-form-item>

        <el-form-item>
          <el-button
            type="primary"
            size="large"
            :loading="loading"
            @click="submitConfig"
            style="width: 100%; height: 48px; font-size: 16px"
          >
            <el-icon v-if="!loading"><Check /></el-icon>
            生成中转配置
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card
      v-if="result"
      class="result-card"
      shadow="hover"
    >
      <template #header>
        <div class="card-header success">
          <el-icon size="24" color="#67C23A"><CircleCheck /></el-icon>
          <span>生成成功</span>
        </div>
      </template>

      <div class="result-content">
        <div class="result-item">
          <div class="result-label">
            <el-icon><Connection /></el-icon>
            配置ID
          </div>
          <div class="result-value-wrapper">
            <el-input
              :model-value="result.id"
              readonly
              size="large"
            />
            <el-button
              type="primary"
              link
              @click="copyToClipboard(result.id)"
            >
              复制
            </el-button>
          </div>
        </div>

        <div class="result-item">
          <div class="result-label">
            <el-icon><Link /></el-icon>
            中转地址
          </div>
          <div class="result-value-wrapper">
            <el-input
              :model-value="fullProxyUrl"
              readonly
              size="large"
            />
            <el-button
              type="primary"
              link
              @click="copyToClipboard(fullProxyUrl)"
            >
              复制
            </el-button>
          </div>
          <div class="result-hint">
            使用此地址作为API基础URL，格式：<code>{{ fullProxyUrl }}</code>
          </div>
        </div>

        <div class="result-item">
          <div class="result-label">
            <el-icon><Key /></el-icon>
            中转密钥
          </div>
          <div class="result-value-wrapper">
            <el-input
              :model-value="result.proxy_key"
              type="password"
              readonly
              size="large"
              show-password
            />
            <el-button
              type="primary"
              link
              @click="copyToClipboard(result.proxy_key)"
            >
              复制
            </el-button>
          </div>
          <div class="result-hint">
            使用此密钥进行API调用验证
          </div>
        </div>

        <div class="action-buttons">
          <el-button type="primary" size="large" @click="goToTest">
            <el-icon><Cpu /></el-icon>
            前往测试
          </el-button>
        </div>
      </div>
    </el-card>

    <el-card class="info-card" shadow="never">
      <template #header>
        <div class="card-header">
          <el-icon size="20"><InfoFilled /></el-icon>
          <span>使用说明</span>
        </div>
      </template>

      <el-descriptions :column="1" border>
        <el-descriptions-item label="功能说明">
          <ul class="info-list">
            <li>
              <strong>配置管理：</strong>填写您的模型供应商API信息，系统将生成唯一的中转配置
            </li>
            <li>
              <strong>API中转：</strong>使用生成的中转地址和密钥进行API调用，系统会自动转发到对应供应商
            </li>
            <li>
              <strong>格式兼容：</strong>全程使用OpenAI格式进行请求和响应，无需修改现有代码
            </li>
            <li>
              <strong>实时记录：</strong>所有API调用都会被记录，方便监控和调试
            </li>
          </ul>
        </el-descriptions-item>
        <el-descriptions-item label="支持的供应商">
          <el-tag type="primary" effect="plain" style="margin-right: 8px">OpenAI</el-tag>
          <el-tag type="success" effect="plain" style="margin-right: 8px">Anthropic</el-tag>
          <el-tag type="warning" effect="plain" style="margin-right: 8px">智谱AI</el-tag>
          <el-tag type="danger" effect="plain" style="margin-right: 8px">DeepSeek</el-tag>
          <el-tag type="info" effect="plain" style="margin-right: 8px">阿里千问</el-tag>
          <el-tag effect="plain">自定义供应商</el-tag>
        </el-descriptions-item>
      </el-descriptions>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, computed } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { getProviders, createConfig } from '../api'

const router = useRouter()

const loading = ref(false)
const providers = ref([])
const result = ref(null)

const configForm = reactive({
  provider: '',
  baseUrl: '',
  apiKey: ''
})

const formRules = {
  provider: [{ required: true, message: '请选择模型供应商', trigger: 'change' }],
  baseUrl: [{ required: true, message: '请输入API地址', trigger: 'blur' }],
  apiKey: [{ required: true, message: '请输入API密钥', trigger: 'blur' }]
}

const fullProxyUrl = computed(() => {
  if (!result.value) return ''
  const baseUrl = window.location.origin
  return `${baseUrl}${result.value.proxy_url}`
})

const loadProviders = async () => {
  try {
    const response = await getProviders()
    providers.value = response.data
  } catch (error) {
    console.error('加载供应商列表失败:', error)
  }
}

const handleProviderChange = (providerName) => {
  const provider = providers.value.find(p => p.name === providerName)
  if (provider && provider.default_base_url) {
    configForm.baseUrl = provider.default_base_url
  }
}

const submitConfig = async () => {
  loading.value = true
  try {
    const response = await createConfig({
      provider: configForm.provider,
      base_url: configForm.baseUrl,
      api_key: configForm.apiKey
    })
    result.value = response.data
    ElMessage.success('配置生成成功！')
    
    const existingConfigs = JSON.parse(localStorage.getItem('apiConfigs') || '[]')
    const exists = existingConfigs.find(c => c.id === result.value.id)
    if (!exists) {
      existingConfigs.push({
        ...result.value,
        fullUrl: fullProxyUrl.value,
        originalBaseUrl: configForm.baseUrl,
        originalApiKey: configForm.apiKey,
        createdAt: new Date().toISOString()
      })
      localStorage.setItem('apiConfigs', JSON.stringify(existingConfigs))
    }
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '生成配置失败')
  } finally {
    loading.value = false
  }
}

const copyToClipboard = async (text) => {
  try {
    await navigator.clipboard.writeText(text)
    ElMessage.success('已复制到剪贴板')
  } catch (error) {
    ElMessage.error('复制失败，请手动复制')
  }
}

const goToTest = () => {
  router.push({
    path: '/test',
    query: {
      configId: result.value.id,
      url: fullProxyUrl.value,
      key: result.value.proxy_key
    }
  })
}

loadProviders()
</script>

<style scoped>
.config-page {
  max-width: 900px;
  margin: 0 auto;
}

.form-card {
  margin-bottom: 24px;
  border-radius: 12px;
}

.result-card {
  margin-bottom: 24px;
  border-radius: 12px;
  border: 1px solid #67C23A;
}

.info-card {
  border-radius: 12px;
  background: linear-gradient(135deg, #f5f7fa 0%, #e4e8ec 100%);
}

.card-header {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 18px;
  font-weight: 600;
}

.card-header.success {
  color: #67C23A;
}

.config-form {
  max-width: 600px;
  margin: 0 auto;
}

.form-hint {
  margin-top: 8px;
  font-size: 12px;
  color: #909399;
}

.result-content {
  padding: 10px 0;
}

.result-item {
  margin-bottom: 24px;
}

.result-item:last-child {
  margin-bottom: 0;
}

.result-label {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  font-weight: 500;
  color: #606266;
  margin-bottom: 12px;
}

.result-value-wrapper {
  display: flex;
  align-items: center;
  gap: 12px;
}

.result-value-wrapper .el-input {
  flex: 1;
}

.result-hint {
  margin-top: 8px;
  font-size: 12px;
  color: #909399;
  padding-left: 4px;
}

.result-hint code {
  background: #f0f2f5;
  padding: 2px 6px;
  border-radius: 4px;
  font-family: 'Consolas', monospace;
  color: #409EFF;
}

.action-buttons {
  margin-top: 30px;
  text-align: center;
}

.info-list {
  list-style: none;
  padding: 0;
  margin: 0;
}

.info-list li {
  margin-bottom: 12px;
  line-height: 1.6;
}

.info-list li:last-child {
  margin-bottom: 0;
}

.info-list li strong {
  color: #303133;
}

:deep(.el-descriptions__label) {
  font-weight: 600;
  background-color: #f5f7fa;
}
</style>
