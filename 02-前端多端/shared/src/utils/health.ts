/** 体检报告通用展示工具：桌面端与手机端共用，保证严重度排序与文案一致。 */
import type { DisplayHealth, HopKind, Severity } from '../types';

/** 拓扑跳的固定中文名（label 是各跳的具体值，kind 才是位置名） */
export const HOP_NAMES: Record<HopKind, string> = {
  gpu: '显卡',
  port: '接口',
  cable: '线缆',
  hub: '扩展坞',
  display: '显示器',
};

/** 严重度 → 排序权重：问题在前、提示在后 */
export const SEV_ORDER: Record<Severity, number> = { error: 0, warn: 1, info: 2, ok: 3 };

export function sortChecks(list: DisplayHealth['checks']): DisplayHealth['checks'] {
  return [...list].sort((a, b) => SEV_ORDER[a.severity] - SEV_ORDER[b.severity] || a.id.localeCompare(b.id));
}

export function sevLabel(s: Severity): string {
  return s === 'error' ? '问题' : s === 'warn' ? '建议' : s === 'info' ? '提示' : '正常';
}

export function fmtMode(d: DisplayHealth): string {
  if (!d.connected) return '未在活动路径上';
  const hz = d.current_hz != null ? ` @${d.current_hz}Hz` : '';
  return `${d.current_resolution || '?'}${hz}`;
}
