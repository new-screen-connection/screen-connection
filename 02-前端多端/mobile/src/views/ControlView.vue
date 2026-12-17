<script setup lang="ts">
import { onMounted, ref } from 'vue';
import { act, setStatus, store } from '@shared/store';
import { errText, invoke } from '@shared/api/tauri';
import { CMD, type ApplyReport, type DisplayInfo, type Profile } from '@shared/types';
import Card from '@shared/components/Card.vue';
import Icon from '@shared/components/Icon.vue';
import DisplayCard from '@shared/components/DisplayCard.vue';

const displays = ref<DisplayInfo[]>([]);
const loadingDisplays = ref(true);

const profiles = ref<Profile[]>([]);
const loadingProfiles = ref(true);
const applyingId = ref('');
const profileResult = ref<{ text: string; ok: boolean } | null>(null);

async function loadDisplays(silent = false): Promise<void> {
  if (!silent) loadingDisplays.value = true;
  try {
    displays.value = (await invoke<DisplayInfo[]>(CMD.getDisplays)) ?? [];
  } catch (e) {
    setStatus(errText(e), false);
  } finally {
    loadingDisplays.value = false;
  }
}

async function loadProfiles(silent = false): Promise<void> {
  if (!silent) loadingProfiles.value = true;
  try {
    profiles.value = (await invoke<Profile[]>(CMD.profilesList)) ?? [];
  } catch (e) {
    setStatus(errText(e), false);
  } finally {
    loadingProfiles.value = false;
  }
}

// ---------- 快捷动作（与桌面端总览同一组后端命令） ----------

function screenOff(): void {
  void act(() => invoke(CMD.screenOff), '已进入待机，触碰鼠标或键盘即可唤醒');
}

function screenWake(): void {
  void act(() => invoke(CMD.screenWake), '已唤醒屏幕');
}

function spanForeground(): void {
  void act(
    async () => invoke<string>(CMD.spanForeground, { mode: 2 }),
    (r) => String(r || '已铺满前台窗口'),
  );
}

function restoreForeground(): void {
  void act(() => invoke(CMD.restoreForeground), '已还原上一个被铺满的窗口');
}

// ---------- 场景档：手机端只做一键应用，创建/编辑/自动触发留在电脑端 ----------

function profileMeta(p: Profile): string {
  const n = p.targets.displays.length;
  return `${n} 块屏${p.auto ? ' · 自动' : ''}`;
}

function applyProfile(p: Profile): void {
  if (applyingId.value) return;
  applyingId.value = p.id;
  profileResult.value = null;
  void act(
    async () => {
      const r = await invoke<ApplyReport>(CMD.profileApply, { id: p.id });
      if (r.rolled_back) {
        profileResult.value = { text: `「${p.name}」应用失败，已整体回滚，原状态未变`, ok: false };
      } else if (r.ok) {
        profileResult.value = { text: `「${p.name}」已应用，全部设置核验一致`, ok: true };
      } else {
        const pass = r.steps.filter((s) => s.ok).length;
        profileResult.value = { text: `「${p.name}」部分生效（${pass}/${r.steps.length} 项），个别项当前设备不支持`, ok: true };
      }
      return r;
    },
    (r: ApplyReport) => {
      if (r.rolled_back) return `「${p.name}」应用失败，已回滚`;
      if (r.ok) return `已切换到「${p.name}」`;
      return `「${p.name}」部分生效`;
    },
  ).finally(() => {
    applyingId.value = '';
  });
}

onMounted(() => {
  void loadDisplays();
  void loadProfiles();
});
</script>

<template>
  <div class="m-view">
    <div class="m-view-head">
      <h1 class="m-view-title">控制台</h1>
      <p class="m-view-sub">常用动作一触即达</p>
    </div>

    <div class="m-quick-grid">
      <button class="m-quick-tile" type="button" :disabled="store.busy" @click="screenOff">
        <span class="m-quick-ic"><Icon name="moon" :size="20" /></span>
        <span class="m-quick-text"><b>全部待机</b><small>屏幕休眠</small></span>
      </button>
      <button class="m-quick-tile" type="button" :disabled="store.busy" @click="screenWake">
        <span class="m-quick-ic"><Icon name="sun" :size="20" /></span>
        <span class="m-quick-text"><b>唤醒屏幕</b><small>恢复显示</small></span>
      </button>
      <button class="m-quick-tile" type="button" :disabled="store.busy" @click="spanForeground">
        <span class="m-quick-ic"><Icon name="span" :size="20" /></span>
        <span class="m-quick-text"><b>铺满窗口</b><small>跨屏展示</small></span>
      </button>
      <button class="m-quick-tile" type="button" :disabled="store.busy" @click="restoreForeground">
        <span class="m-quick-ic"><Icon name="restore" :size="20" /></span>
        <span class="m-quick-text"><b>还原窗口</b><small>恢复原大小</small></span>
      </button>
    </div>

    <Card title="场景档" icon="target">
      <template #actions>
        <button class="btn sm" type="button" :disabled="loadingProfiles" @click="loadProfiles()">
          <Icon name="refresh" :size="13" />刷新
        </button>
      </template>

      <div v-if="loadingProfiles" class="m-empty">正在读取场景档…</div>
      <div v-else-if="profiles.length === 0" class="m-empty">还没有场景档，请在电脑端创建。</div>
      <div v-else class="m-profile-scroll">
        <button
          v-for="p in profiles"
          :key="p.id"
          class="m-profile-chip"
          :class="{ applying: applyingId === p.id }"
          type="button"
          :disabled="store.busy"
          @click="applyProfile(p)"
        >
          <span class="m-profile-name">{{ p.name }}</span>
          <span class="m-profile-meta">{{ applyingId === p.id ? '正在应用…' : profileMeta(p) }}</span>
        </button>
      </div>
      <p v-if="profileResult" class="m-profile-result" :class="{ bad: !profileResult.ok }">{{ profileResult.text }}</p>
      <p class="m-hint">点一下即可切换整套显示设置；新建、重命名和自动触发请到电脑端操作。</p>
    </Card>

    <Card title="显示器" icon="monitor">
      <template #actions>
        <button class="btn sm" type="button" :disabled="loadingDisplays" @click="loadDisplays()">
          <Icon name="refresh" :size="13" />刷新
        </button>
      </template>
      <div v-if="loadingDisplays" class="m-empty">正在读取显示器…</div>
      <div v-else-if="displays.length === 0" class="m-empty">未检测到显示器</div>
      <div v-else class="display-grid">
        <DisplayCard v-for="d in displays" :key="d.id" :display="d" @refreshed="loadDisplays(true)" />
      </div>
    </Card>
  </div>
</template>
