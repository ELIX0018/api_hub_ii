<template>
  <el-config-provider :locale="zhCn">
    <el-container class="app-container">
      <el-header class="header">
        <div class="header-content">
          <div class="logo">
            <el-icon size="30"><Connection /></el-icon>
            <span class="logo-text">API Gateway</span>
          </div>
          <el-menu
            :default-active="activeMenu"
            class="header-menu"
            mode="horizontal"
            background-color="transparent"
            text-color="#fff"
            active-text-color="#409EFF"
          >
            <el-menu-item index="/" @click="navigateTo('/')">
              <el-icon><Setting /></el-icon>
              <span>配置管理</span>
            </el-menu-item>
            <el-menu-item index="/test" @click="navigateTo('/test')">
              <el-icon><Cpu /></el-icon>
              <span>API测试</span>
            </el-menu-item>
            <el-menu-item index="/monitor" class="monitor-menu-item" @click="handleMonitorClick">
              <el-icon><DataLine /></el-icon>
              <span>流量监控</span>
            </el-menu-item>
          </el-menu>
        </div>
      </el-header>
      <el-main class="main-content">
        <router-view />
      </el-main>
    </el-container>

    <el-dialog
      v-model="passwordDialogVisible"
      title="验证身份"
      width="400px"
      :close-on-click-modal="false"
      :close-on-press-escape="false"
    >
      <el-form
        ref="passwordFormRef"
        :model="passwordForm"
        :rules="passwordRules"
        label-position="top"
      >
        <el-form-item label="请输入验证密码" prop="password">
          <el-input
            v-model="passwordForm.password"
            type="password"
            placeholder="请输入密码访问流量监控页面"
            size="large"
            show-password
            @keyup.enter="submitPassword"
          >
            <template #prefix>
              <el-icon><Lock /></el-icon>
            </template>
          </el-input>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="passwordDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="verifyingPassword" @click="submitPassword">
          确认
        </el-button>
      </template>
    </el-dialog>
  </el-config-provider>
</template>

<script setup>
import { ref, watch, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import zhCn from 'element-plus/es/locale/lang/zh-cn'
import { verifyMonitorPassword } from './api'

const route = useRoute()
const router = useRouter()
const activeMenu = ref('/')

const passwordDialogVisible = ref(false)
const verifyingPassword = ref(false)
const passwordFormRef = ref(null)
const passwordForm = ref({
  password: ''
})

const passwordRules = {
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }]
}

watch(() => route.path, (path) => {
  activeMenu.value = path
}, { immediate: true })

onMounted(() => {
  if (route.query.redirect === '/monitor') {
    const isAuthenticated = localStorage.getItem('monitorAuthenticated') === 'true'
    if (!isAuthenticated) {
      passwordForm.value.password = ''
      passwordDialogVisible.value = true
    }
  }
})

const navigateTo = (path) => {
  router.push(path)
}

const handleMonitorClick = () => {
  const isAuthenticated = localStorage.getItem('monitorAuthenticated') === 'true'
  if (isAuthenticated) {
    router.push('/monitor')
    return
  }
  
  passwordForm.value.password = ''
  passwordDialogVisible.value = true
}

const submitPassword = async () => {
  if (!passwordFormRef.value) return
  
  const valid = await passwordFormRef.value.validate((valid) => {
    if (!valid) return false
    return true
  })
  
  if (!valid) return
  
  verifyingPassword.value = true
  try {
    await verifyMonitorPassword(passwordForm.value.password)
    localStorage.setItem('monitorAuthenticated', 'true')
    ElMessage.success('验证成功')
    passwordDialogVisible.value = false
    router.push('/monitor')
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '密码错误')
  } finally {
    verifyingPassword.value = false
  }
}
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
  background-color: #f5f7fa;
}

#app {
  min-height: 100vh;
}
</style>

<style scoped>
.app-container {
  min-height: 100vh;
}

.header {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 0 40px;
  height: 64px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.15);
}

.header-content {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 100%;
}

.logo {
  display: flex;
  align-items: center;
  color: white;
  gap: 12px;
}

.logo-text {
  font-size: 20px;
  font-weight: 600;
  letter-spacing: 1px;
}

.header-menu {
  border-bottom: none;
}

.header-menu .el-menu-item {
  height: 64px;
  line-height: 64px;
  font-size: 15px;
  color: #fff !important;
}

.header-menu .el-menu-item:hover {
  background-color: rgba(255, 255, 255, 0.1) !important;
}

.header-menu .el-menu-item.is-active {
  color: #409EFF !important;
  border-bottom: 2px solid #409EFF;
}

.header-menu .monitor-menu-item:not(.is-active) {
  color: #409EFF !important;
}

.main-content {
  padding: 30px 40px;
  background-color: #f5f7fa;
}
</style>
