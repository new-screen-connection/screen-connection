<script setup lang="ts">
import { onMounted, ref } from 'vue';
import { setStatus } from '@shared/store';
import { errText, invoke } from '@shared/api/tauri';
import { CMD, type BatteryInfo } from '@shared/types';
import Card from '@shared/components/Card.vue';
import Icon from '@shared/components/Icon.vue';

const batteries = ref<BatteryInfo[]>([]);
const loading = ref(true);

function barClass(pct: number): string {
  if (pct < 20) return 'low';
  if (pct < 45) return 'mid';
  return '';
}

async function load(): Promise<void> {
  loading.value = true;
  try {
    batteries.value = (await invoke<BatteryInfo[]>(CMD.getBatteries)) ?? [];
  } catch (e) {
    setStatus(errText(e), false);
  } finally {
    loading.value = false;
  }
}

onMounted(load);
</script>

<template>
  <div class="m-view">
    <div class="m-view-head">
      <h1 class="m-view-title">设备</h1>
      <p class="m-view-sub">带电池的连接设备</p>
    </div>

    <Card title="电池设备" icon="battery">
      <template #actions>
        <button class="btn sm" type="button" :disabled="loading" @click="load">
          <Icon name="refresh" :size="13" />刷新
        </button>
      </template>

      <div v-if="loading" class="m-empty">正在读取带电池的设备…</div>
      <div v-else-if="batteries.length === 0" class="m-empty">未检测到带电池的设备</div>
      <div v-else class="m-battery-list">
        <div v-for="b in batteries" :key="b.name" class="m-battery-card">
          <div class="m-battery-top">
            <div class="m-battery-name">{{ b.name }}</div>
            <span v-if="b.charging || b.on_ac" class="tag main">{{ b.charging ? '充电中' : '外接电源' }}</span>
          </div>
          <div class="m-battery-main">
            <span class="m-battery-pct" :class="barClass(b.percent)">
              {{ b.percent >= 0 ? b.percent + '%' : '--' }}
            </span>
            <div class="m-battery-info">
              <div class="m-battery-bar">
                <i
                  :class="barClass(b.percent)"
                  :style="{ width: (b.percent >= 0 ? Math.min(100, b.percent) : 0) + '%' }"
                ></i>
              </div>
              <div class="m-battery-meta">
                {{ b.conn }}
                <template v-if="b.charging"> · 充电中</template>
                <template v-else-if="b.on_ac"> · 已接电源</template>
                <template v-if="b.health >= 0"> · 健康 {{ b.health }}%</template>
              </div>
            </div>
          </div>
        </div>
      </div>
    </Card>
  </div>
</template>
