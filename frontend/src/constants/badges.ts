import type { BadgeDefinition } from '@/types'

/**
 * 成就勋章定义
 *
 * 每个勋章对应一种(或多种) MemoryEvent 类型，
 * 通过事件计数来决定当前等级。
 */
export const BADGE_DEFINITIONS: BadgeDefinition[] = [
  {
    id: 'streak_star',
    name: '连胜之星',
    icon: 'Trophy',
    description: '连续答对题目，展现实力的稳定性',
    eventTypes: ['streak_correct'],
    gradientFrom: '#FFD700',
    gradientTo: '#FFA500',
    tiers: [
      { tier: 'bronze', threshold: 1, label: '铜牌连胜', description: '达成1次连续答对' },
      { tier: 'silver', threshold: 3, label: '银牌连胜', description: '达成3次连续答对' },
      { tier: 'gold', threshold: 8, label: '金牌连胜', description: '达成8次连续答对' },
      { tier: 'diamond', threshold: 20, label: '钻石连胜', description: '达成20次连续答对' },
    ],
  },
  {
    id: 'mastery_master',
    name: '精通大师',
    icon: 'Medal',
    description: '首次掌握知识点，一步步攻克难关',
    eventTypes: ['first_mastery'],
    gradientFrom: '#9B59B6',
    gradientTo: '#8E44AD',
    tiers: [
      { tier: 'bronze', threshold: 1, label: '铜牌精通', description: '首次掌握1个知识点' },
      { tier: 'silver', threshold: 5, label: '银牌精通', description: '掌握5个知识点' },
      { tier: 'gold', threshold: 15, label: '金牌精通', description: '掌握15个知识点' },
      { tier: 'diamond', threshold: 30, label: '钻石精通', description: '掌握30个知识点' },
    ],
  },
  {
    id: 'difficulty_breaker',
    name: '难度突破',
    icon: 'Promotion',
    description: '在高难度题目上取得突破，勇攀高峰',
    eventTypes: ['difficulty_breakthrough'],
    gradientFrom: '#FF9F43',
    gradientTo: '#E67E22',
    tiers: [
      { tier: 'bronze', threshold: 1, label: '铜牌突破', description: '完成1次难度突破' },
      { tier: 'silver', threshold: 3, label: '银牌突破', description: '完成3次难度突破' },
      { tier: 'gold', threshold: 8, label: '金牌突破', description: '完成8次难度突破' },
      { tier: 'diamond', threshold: 15, label: '钻石突破', description: '完成15次难度突破' },
    ],
  },
  {
    id: 'memory_guardian',
    name: '记忆守护',
    icon: 'ShieldCheck',
    description: '记忆保持良好，巩固复习有成效',
    eventTypes: ['retention_confirmed'],
    gradientFrom: '#4ECDC4',
    gradientTo: '#44A08D',
    tiers: [
      { tier: 'bronze', threshold: 1, label: '铜牌守护', description: '记忆保持确认1次' },
      { tier: 'silver', threshold: 5, label: '银牌守护', description: '记忆保持确认5次' },
      { tier: 'gold', threshold: 10, label: '金牌守护', description: '记忆保持确认10次' },
      { tier: 'diamond', threshold: 20, label: '钻石守护', description: '记忆保持确认20次' },
    ],
  },
  {
    id: 'speed_pioneer',
    name: '速度先锋',
    icon: 'Timer',
    description: '快速掌握知识点，学习效率出众',
    eventTypes: ['speed_milestone'],
    gradientFrom: '#5DADE2',
    gradientTo: '#3498DB',
    tiers: [
      { tier: 'bronze', threshold: 1, label: '铜牌速度', description: '达到中等记忆速度' },
      { tier: 'silver', threshold: 3, label: '银牌速度', description: '达成3次速度里程碑' },
      { tier: 'gold', threshold: 8, label: '金牌速度', description: '达成8次速度里程碑' },
      { tier: 'diamond', threshold: 15, label: '钻石速度', description: '达成15次速度里程碑' },
    ],
  },
  {
    id: 'training_master',
    name: '训练达人',
    icon: 'Calendar',
    description: '坚持训练，持续学习的毅力之星',
    eventTypes: ['session_summary'],
    gradientFrom: '#FF6B6B',
    gradientTo: '#EE5A5A',
    tiers: [
      { tier: 'bronze', threshold: 3, label: '铜牌训练', description: '完成3次训练' },
      { tier: 'silver', threshold: 10, label: '银牌训练', description: '完成10次训练' },
      { tier: 'gold', threshold: 30, label: '金牌训练', description: '完成30次训练' },
      { tier: 'diamond', threshold: 60, label: '钻石训练', description: '完成60次训练' },
    ],
  },
]

/**
 * 等级对应的视觉配置
 */
export const TIER_VISUAL_CONFIG: Record<string, {
  borderColor: string
  bgColor: string
  label: string
  animationClass: string
}> = {
  none: {
    borderColor: '#C0C4CC',
    bgColor: '#F5F7FA',
    label: '未解锁',
    animationClass: '',
  },
  bronze: {
    borderColor: '#CD7F32',
    bgColor: '#FDF6EC',
    label: '铜牌',
    animationClass: 'badge-bronze',
  },
  silver: {
    borderColor: '#C0C0C0',
    bgColor: '#F4F4F5',
    label: '银牌',
    animationClass: 'badge-silver',
  },
  gold: {
    borderColor: '#FFD700',
    bgColor: '#FFF9E6',
    label: '金牌',
    animationClass: 'badge-gold',
  },
  diamond: {
    borderColor: '#B9F2FF',
    bgColor: '#F0FFFF',
    label: '钻石',
    animationClass: 'badge-diamond',
  },
}
