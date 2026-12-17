<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue';
import { dismissError, store } from '@shared/store';
import { invoke, isTauri } from '@shared/api/tauri';
import { currentTheme, initTheme, toggleTheme, type ThemeMode } from '@shared/theme';
import Icon from '@shared/components/Icon.vue';
import appIcon from './assets/app-icon.png';
import ControlView from './views/ControlView.vue';
import HealthView from './views/HealthView.vue';
import AssistantView from './views/AssistantView.vue';
import DevicesView from './views/DevicesView.vue';

const tabs = {
  control: { label: '控制', icon: 'monitor', comp: ControlView },
  health: { label: '体检', icon: 'gauge', comp: HealthView },
  assistant: { label: '助手', icon: 'chat', comp: AssistantView },
  devices: { label: '设备', icon: 'battery', comp: DevicesView },
} as const;

type TabKey = keyof typeof tabs;

function tabFromHash(): TabKey {
  const h = window.location.hash.replace(/^#\/?/, '');
  return (h in tabs ? h : 'control') as TabKey;
}

const current = ref<TabKey>(tabFromHash());
watch(current, (k) => {
  if (window.location.hash !== '#' + k) window.history.replaceState(null, '', '#' + k);
});

initTheme();
const theme = ref<ThemeMode>(currentTheme());
function flipTheme(): void {
  theme.value = toggleTheme();
}

const native = isTauri();
const platformLabel = ref('检测中');
const toast = ref<string | null>(null);
let toastTimer: number | undefined;

watch(
  () => [store.status, store.statusOk] as const,
  ([text, ok]) => {
    window.clearTimeout(toastTimer);
    if (!ok) {
      toast.value = null;
      return;
    }
    if (!text || text === '就绪') return;
    toast.value = text;
    toastTimer = window.setTimeout(() => {
      toast.value = null;
    }, 2400);
  },
);

function onNavigate(e: Event): void {
  const key = (e as CustomEvent<string>).detail;
  if (key in tabs) current.value = key as TabKey;
}

function onHashChange(): void {
  const key = tabFromHash();
  if (key !== current.value) current.value = key;
}

onMounted(async () => {
  window.addEventListener('sc:navigate', onNavigate);
  window.addEventListener('hashchange', onHashChange);
  try {
    store.platform = await invoke<string>('get_platform');
  } catch {
    store.platform = '';
  }
  platformLabel.value =
    store.platform === 'darwin' ? 'macOS' : store.platform === 'windows' ? 'Windows' : store.platform || '未知平台';
  try {
    store.version = String(await invoke<string>('get_version'));
  } catch {
    store.version = '';
  }
});

onBeforeUnmount(() => {
  window.removeEventListener('sc:navigate', onNavigate);
  window.removeEventListener('hashchange', onHashChange);
  window.clearTimeout(toastTimer);
});
</script>

<template>
  <div class="m-shell">
    <header class="m-header">
      <div class="m-brand">
        <img class="m-brand-mark" :src="appIcon" alt="多屏连" />
        <div class="m-brand-text">
          <div class="m-brand-name">多屏连</div>
          <div class="m-brand-sub">{{ store.version || 'v0.4.1' }} · {{ native ? '手机端' : '演示数据' }}</div>
        </div>
      </div>
      <div class="m-header-actions">
        <span class="m-mode-pill" :class="{ local: native }" :title="native ? '已连接后端' : '浏览器预览（模拟数据）'">
          <span class="m-dot"></span>{{ platformLabel }}
        </span>
        <button
          class="m-icon-btn"
          type="button"
          :aria-label="theme === 'dark' ? '切换白天模式' : '切换夜晚模式'"
          @click="flipTheme"
        >
          <Icon :name="theme === 'dark' ? 'moon' : 'sun'" :size="17" />
        </button>
      </div>
    </header>

    <main class="m-main" :class="{ 'm-main-flush': current === 'assistant' }">
      <KeepAlive>
        <component :is="tabs[current].comp" />
      </KeepAlive>
    </main>

    <nav class="m-nav" aria-label="主导航">
      <button
        v-for="(t, key) in tabs"
        :key="key"
        class="m-nav-item"
        :class="{ active: current === key }"
        type="button"
        :aria-current="current === key ? 'page' : undefined"
        @click="current = key as TabKey"
      >
        <span class="m-nav-ic"><Icon :name="t.icon" :size="21" /></span>
        <span class="m-nav-label">{{ t.label }}</span>
      </button>
    </nav>

    <div v-if="store.errorOpen && !store.statusOk" class="m-error" role="alert">
      <div class="m-error-text">{{ store.status }}</div>
      <button class="m-error-btn" type="button" @click="dismissError">知道了</button>
    </div>
    <div v-else-if="toast" class="m-toast" role="status">{{ toast }}</div>
  </div>
</template>
