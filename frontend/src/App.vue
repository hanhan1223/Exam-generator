<template>
  <el-container class="app-container">
    <el-aside width="220px" class="app-aside">
      <div class="logo">
        <h2>智能出题系统</h2>
      </div>
      <el-menu
        :default-active="route.path"
        router
        background-color="#304156"
        text-color="#bfcbd9"
        active-text-color="#409eff"
      >
        <el-menu-item index="/dashboard">
          <el-icon><Monitor /></el-icon>
          <span>首页</span>
        </el-menu-item>
        <el-menu-item index="/questions">
          <el-icon><Collection /></el-icon>
          <span>题库管理</span>
        </el-menu-item>
        <el-menu-item index="/questions/create">
          <el-icon><MagicStick /></el-icon>
          <span>AI 出题</span>
        </el-menu-item>
        <el-menu-item index="/papers">
          <el-icon><Document /></el-icon>
          <span>试卷列表</span>
        </el-menu-item>
        <el-menu-item index="/papers/build">
          <el-icon><Edit /></el-icon>
          <span>组卷</span>
        </el-menu-item>
        <el-menu-item index="/textbooks">
          <el-icon><Reading /></el-icon>
          <span>教材分析</span>
        </el-menu-item>
        <el-menu-item index="/scrapers">
          <el-icon><Connection /></el-icon>
          <span>题目爬取</span>
        </el-menu-item>
      </el-menu>
    </el-aside>
    <el-main class="app-main">
      <router-view />
    </el-main>
  </el-container>
</template>

<script setup>
import { useRoute } from 'vue-router'
import { Monitor, Collection, MagicStick, Document, Edit, Reading, Connection } from '@element-plus/icons-vue'

const route = useRoute()
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}
html, body, #app {
  height: 100%;
  font-family: 'Microsoft YaHei', sans-serif;
}
.app-container {
  height: 100vh;
}
.app-aside {
  background-color: #304156;
  overflow-y: auto;
}
.logo {
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
}
.logo h2 {
  font-size: 16px;
  font-weight: 600;
}
.app-main {
  background-color: #f0f2f5;
  padding: 20px;
  overflow-y: auto;
}
</style>
