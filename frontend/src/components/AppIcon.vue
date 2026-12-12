<!-- 统一图标组件（M-07）：基于 lucide-vue-next，业务图标一律用 SVG，替换 emoji。
  用法：<AppIcon name="folder" :size="18" />
  name 使用语义 kebab 名（folder/lock/sparkles/file-text/...），内部映射到 lucide 组件。
-->
<template>
  <component :is="comp" :size="size" :stroke-width="strokeWidth" class="app-icon" aria-hidden="true" />
</template>

<script setup>
import { computed } from 'vue'
import {
  Folder, Lock, Sparkles, FileText, BookOpen, Presentation, Search, ClipboardList,
  ShieldAlert, Puzzle, Lightbulb, Bell, HelpCircle, Plus, Upload, Trash2, Pencil,
  Check, X, Settings, Home, Download, Share2, Tag, Info, Clock, ListChecks,
  MessageSquare, Network, Microscope, Package, Layers, RotateCcw, ChevronRight,
  GraduationCap, Compass, Wrench, Cpu, Server,
} from 'lucide-vue-next'

const props = defineProps({
  name: { type: String, default: 'info' },
  size: { type: [Number, String], default: 18 },
  strokeWidth: { type: Number, default: 2 },
})

// 语义名 → lucide 组件
const MAP = {
  folder: Folder, lock: Lock, sparkles: Sparkles, 'file-text': FileText, 'book-open': BookOpen,
  presentation: Presentation, search: Search, 'clipboard-list': ClipboardList, 'shield-alert': ShieldAlert,
  puzzle: Puzzle, lightbulb: Lightbulb, bell: Bell, 'help-circle': HelpCircle, plus: Plus, upload: Upload,
  trash: Trash2, pencil: Pencil, check: Check, x: X, settings: Settings, home: Home, download: Download,
  share: Share2, tag: Tag, info: Info, clock: Clock, 'list-checks': ListChecks, message: MessageSquare,
  network: Network, microscope: Microscope, package: Package, layers: Layers, 'rotate-ccw': RotateCcw,
  chevron: ChevronRight,
  'graduation-cap': GraduationCap, compass: Compass, wrench: Wrench,
  cpu: Cpu, server: Server,
  // 语义别名
  success: Check, warning: ShieldAlert, error: X,
}
const comp = computed(() => MAP[props.name] || Info)
</script>

<style scoped>
.app-icon { display: inline-block; vertical-align: middle; flex-shrink: 0; }
</style>