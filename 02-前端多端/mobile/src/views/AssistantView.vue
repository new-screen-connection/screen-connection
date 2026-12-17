<script setup lang="ts">
/** 手机端助手：全高排障对话，复用共享 ChatPanel（与桌面端同一套本地规则与修复流程）。 */
import ChatPanel from '@shared/components/ChatPanel.vue';
</script>

<template>
  <div class="m-agent">
    <div class="m-agent-head">
      <div>
        <h1 class="m-view-title">排障助手</h1>
        <p class="m-view-sub">描述问题先跑体检，再给结论和修复按钮</p>
      </div>
    </div>
    <div class="m-agent-body">
      <ChatPanel />
    </div>
  </div>
</template>
