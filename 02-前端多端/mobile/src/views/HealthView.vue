<script setup lang="ts">
import { onMounted, ref } from 'vue';
import { invoke, errText } from '@shared/api/tauri';
import { act, setStatus, store } from '@shared/store';
import {
  CMD,
  INPUT_SOURCES,
  REPAIR_LABELS,
  type HealthReport,
  type RepairOutcome,
  type RepairResult,
} from '@shared/types';
import { HOP_NAMES, fmtMode, sevLabel, sortChecks } from '@shared/utils/health';
import Card from '@shared/components/Card.vue';
import Icon from '@shared/components/Icon.vue';

const report = ref<HealthReport | null>(null);
const loaded = ref(false);
const expanded = ref<Set<string>>(new Set());

// ---------- 便携屏建议勾选（与桌面端共用本地存储 key，标记仅在本机生效） ----------

const PORTABLE_DONE_KEY = 'sc_portable_done_v1';

function loadAdviceDone(): Record<string, boolean> {
  try {
    const raw = localStorage.getItem(PORTABLE_DONE_KEY);
    return raw ? (JSON.parse(raw) as Record<string, boolean>) : {};
  } catch {
    return {};
  }
}

const adviceDone = ref<Record<string, boolean>>(loadAdviceDone());

function isAdviceDone(displayId: string, advice: string): boolean {
  return adviceDone.value[`${displayId}::${advice}`] === true;
}

function toggleAdvice(displayId: string, advice: string): void {
  const key = `${displayId}::${advice}`;
  const next = { ...adviceDone.value };
  if (next[key]) delete next[key];
  else next[key] = true;
  adviceDone.value = next;
  try {
    localStorage.setItem(PORTABLE_DONE_KEY, JSON.stringify(next));
  } catch {
    // 存不进 localStorage 就只在本会话生效
  }
}

async function loadReport(): Promise<void> {
  report.value = await invoke<HealthReport>(CMD.healthReport);
  loaded.value = true;
}

const refresh = (): void => {
  void act(async () => {
    await loadReport();
    expanded.value = new Set();
  }, '体检完成');
};

function toggle(key: string): void {
  const next = new Set(expanded.value);
  if (next.has(key)) next.delete(key);
  else next.add(key);
  expanded.value = next;
}

// ---------- 修复动作：逐个确认执行，成功后自动重跑体检 ----------

const repairResults = ref<Record<string, RepairOutcome>>({});
const repairAsk = ref<string | null>(null);
const repairPending = ref<string | null>(null);

function fixLabel(id: string): string {
  return REPAIR_LABELS[id]?.label ?? id;
}

function fixDesc(id: string | null): string {
  return id ? (REPAIR_LABELS[id]?.desc ?? '') : '';
}

function repairBadge(r: RepairResult): string {
  return r === 'applied' ? '已执行' : r === 'not_applicable' ? '不适用' : '未成功';
}

function askRepair(displayId: string, checkId: string, fix: string): void {
  const key = `${displayId}:${checkId}`;
  if (repairAsk.value === key) {
    cancelAsk();
    return;
  }
  repairAsk.value = key;
  repairPending.value = fix;
}

function cancelAsk(): void {
  repairAsk.value = null;
  repairPending.value = null;
}

function confirmRepair(displayId: string, checkId: string, fix: string): void {
  cancelAsk();
  void runRepair(displayId, checkId, fix);
}

function pickInput(displayId: string, checkId: string, value: string): void {
  cancelAsk();
  void runRepair(displayId, checkId, 'switch_input', value);
}

async function runRepair(displayId: string, checkId: string, fix: string, value?: string): Promise<void> {
  const key = `${displayId}:${checkId}`;
  await act(
    async () => {
      const o = await invoke<RepairOutcome>(CMD.repairAction, {
        action: fix,
        displayId,
        value: value ?? null,
      });
      repairResults.value = { ...repairResults.value, [key]: o };
      if (o.result === 'applied') {
        await loadReport();
        expanded.value = new Set([...expanded.value, key]);
      }
      return o;
    },
    (o: RepairOutcome) => {
      if (o.result === 'applied') return `${fixLabel(fix)}已执行`;
      if (o.result === 'not_applicable') return `${fixLabel(fix)}：当前环境不适用`;
      return `${fixLabel(fix)}未成功`;
    },
  );
}

onMounted(() => {
  void loadReport().catch((e) => {
    loaded.value = true;
    setStatus(errText(e), false);
  });
});
</script>

<template>
  <div class="m-view">
    <div class="m-view-head">
      <h1 class="m-view-title">体检</h1>
      <p class="m-view-sub">逐屏检查连接质量与设置</p>
    </div>

    <Card title="体检结论" icon="gauge">
      <template #actions>
        <button class="btn sm" type="button" :disabled="store.busy" @click="refresh">
          <Icon name="refresh" :size="13" />重新体检
        </button>
      </template>
      <div v-if="!loaded" class="m-empty">正在体检，请稍候…</div>
      <template v-else-if="report">
        <div class="m-health-counts">
          <span v-if="report.summary.errors" class="m-chip err">问题 {{ report.summary.errors }}</span>
          <span v-if="report.summary.warnings" class="m-chip warn">建议 {{ report.summary.warnings }}</span>
          <span v-if="report.summary.infos" class="m-chip info">提示 {{ report.summary.infos }}</span>
          <span
            v-if="!report.summary.errors && !report.summary.warnings && !report.summary.infos"
            class="m-chip ok"
          >全部正常</span>
        </div>
        <p class="m-health-line">{{ report.summary.headline }}</p>
        <p class="m-hint">
          {{ report.os_version }} · 应用 v{{ report.app_version }} · {{ report.displays.length }} 台显示器
        </p>
      </template>
    </Card>

    <Card v-if="report?.portable?.length" title="便携屏" icon="battery">
      <div v-for="p in report.portable" :key="p.display_id" class="m-portable">
        <p class="m-portable-name">{{ p.name }}</p>
        <p class="m-portable-conclusion">{{ p.conclusion }}</p>
        <ul class="m-evidence">
          <li v-for="(ev, i) in p.evidence" :key="i">{{ ev }}</li>
        </ul>
        <button
          v-for="a in p.advice"
          :key="a"
          class="m-advice-item"
          :class="{ done: isAdviceDone(p.display_id, a) }"
          type="button"
          @click="toggleAdvice(p.display_id, a)"
        >
          <span class="m-advice-dot"></span>
          <span class="m-advice-text">{{ a }}</span>
          <span v-if="isAdviceDone(p.display_id, a)" class="m-advice-done">已处理</span>
        </button>
      </div>
      <p class="m-hint">本应用无法改变显示器供电，以上为接线与设置建议。</p>
    </Card>

    <Card
      v-for="d in report?.displays ?? []"
      :key="d.display_id"
      :title="d.name"
      :icon="d.connected ? 'monitor' : 'plug'"
    >
      <div class="m-tags">
        <span class="tag" :class="{ off: !d.connected }">{{ fmtMode(d) }}</span>
        <span class="tag" v-if="d.native_resolution" :class="{ off: d.native_resolution !== d.current_resolution }">
          原生 {{ d.native_resolution }}
        </span>
        <span class="tag" :class="{ off: !d.ddc_readable }">
          {{ d.ddc_readable ? 'DDC/CI 可用' : d.ddc_capable ? 'DDC/CI 读不到数据' : 'DDC/CI 不可达' }}
        </span>
        <span class="tag" v-if="d.hdr != null">HDR {{ d.hdr ? '开' : '关' }}</span>
        <span class="tag" v-if="d.color_profile">色彩 {{ d.color_profile }}</span>
      </div>

      <div v-if="d.topology" class="m-topo">
        <div class="m-topo-chain">
          <template v-for="(h, i) in d.topology.hops" :key="d.display_id + ':' + h.kind">
            <span v-if="i" class="m-topo-arrow">→</span>
            <button
              class="m-topo-hop"
              :class="[h.status, { open: expanded.has('t:' + d.display_id + ':' + h.kind) }]"
              type="button"
              @click="toggle('t:' + d.display_id + ':' + h.kind)"
            >
              <span class="m-topo-kind">{{ HOP_NAMES[h.kind] }}</span>
              <span class="m-topo-label">{{ h.label }}</span>
            </button>
          </template>
        </div>
        <template v-for="h in d.topology.hops" :key="'d' + h.kind">
          <p v-if="expanded.has('t:' + d.display_id + ':' + h.kind) && h.detail" class="m-topo-detail">
            {{ h.detail }}
          </p>
        </template>
        <p v-if="d.topology.note" class="m-hint">{{ d.topology.note }}</p>
      </div>

      <p v-if="!d.checks.length" class="m-empty">这块屏没有发现需要留意的地方。</p>

      <div v-else class="m-checks">
        <div
          v-for="c in sortChecks(d.checks)"
          :key="d.display_id + ':' + c.id"
          class="m-check"
          :class="{ open: expanded.has(d.display_id + ':' + c.id) }"
        >
          <button class="m-check-head" type="button" @click="toggle(d.display_id + ':' + c.id)">
            <span class="m-sev-dot" :class="c.severity"></span>
            <span class="m-check-title">{{ c.title }}</span>
            <span class="m-check-sev" :class="c.severity">{{ sevLabel(c.severity) }}</span>
            <Icon name="restore" :size="14" class="m-caret" />
          </button>

          <div v-if="expanded.has(d.display_id + ':' + c.id)" class="m-check-body">
            <p class="m-check-detail">{{ c.detail }}</p>
            <ul class="m-evidence">
              <li v-for="(ev, i) in c.evidence" :key="i">{{ ev }}</li>
            </ul>

            <div v-if="c.fix_ids.length" class="m-fixes">
              <button
                v-for="f in c.fix_ids"
                :key="f"
                class="btn sm"
                type="button"
                :disabled="store.busy"
                :title="REPAIR_LABELS[f]?.desc ?? f"
                @click="askRepair(d.display_id, c.id, f)"
              >
                <Icon name="wrench" :size="12" />{{ fixLabel(f) }}
              </button>
            </div>

            <div v-if="repairAsk === d.display_id + ':' + c.id && repairPending === 'switch_input'" class="m-ask">
              <p class="m-ask-title">切换到哪个输入源？显示器会短暂重新握手。</p>
              <div class="m-ask-actions">
                <button
                  v-for="s in INPUT_SOURCES"
                  :key="s.value"
                  class="btn sm"
                  type="button"
                  :disabled="store.busy"
                  @click="pickInput(d.display_id, c.id, s.value)"
                >
                  {{ s.label }}
                </button>
                <button class="btn sm" type="button" :disabled="store.busy" @click="cancelAsk">取消</button>
              </div>
            </div>

            <div v-else-if="repairAsk === d.display_id + ':' + c.id && repairPending" class="m-ask">
              <p class="m-ask-title">执行「{{ fixLabel(repairPending) }}」？{{ fixDesc(repairPending) }}</p>
              <div class="m-ask-actions">
                <button
                  class="btn sm primary"
                  type="button"
                  :disabled="store.busy"
                  @click="confirmRepair(d.display_id, c.id, repairPending)"
                >
                  确认执行
                </button>
                <button class="btn sm" type="button" :disabled="store.busy" @click="cancelAsk">取消</button>
              </div>
            </div>

            <div
              v-if="repairResults[d.display_id + ':' + c.id]"
              class="m-outcome"
              :class="repairResults[d.display_id + ':' + c.id].result"
            >
              <p class="m-outcome-msg">
                <span class="m-outcome-badge">{{ repairBadge(repairResults[d.display_id + ':' + c.id].result) }}</span>
                {{ repairResults[d.display_id + ':' + c.id].message }}
              </p>
              <p v-if="repairResults[d.display_id + ':' + c.id].changed.length" class="m-outcome-changed">
                回读核验：{{ repairResults[d.display_id + ':' + c.id].changed.join('；') }}
              </p>
            </div>
          </div>
        </div>
      </div>
    </Card>

    <div v-if="loaded && !report?.displays.length" class="m-empty">没有枚举到任何显示器，请检查连接后重新体检。</div>
  </div>
</template>
