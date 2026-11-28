<!-- 通用确认弹窗：基于 AppModal 的危险或高影响操作二次确认 -->
<template>
  <AppModal
    :model-value="modelValue"
    :title="title"
    :persistent="loading"
    max-width="max-w-sm"
    @update:model-value="handleCancel"
  >
    <p class="text-sm leading-6 text-zinc-600">{{ message }}</p>

    <template #footer>
      <div class="flex justify-end gap-2">
        <button type="button" class="toolbar-button" :disabled="loading" @click="handleCancel">
          {{ cancelText }}
        </button>
        <button
          type="button"
          class="inline-flex h-10 items-center justify-center gap-2 rounded-md px-4 text-sm font-medium text-white transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary-500 disabled:cursor-not-allowed disabled:opacity-50"
          :class="danger ? 'bg-red-600 hover:bg-red-700' : 'bg-zinc-950 hover:bg-zinc-800'"
          :disabled="loading"
          @click="handleConfirm"
        >
          <font-awesome-icon v-if="loading" :icon="['fas', 'spinner']" class="fa-spin" aria-hidden="true" />
          {{ confirmText }}
        </button>
      </div>
    </template>
  </AppModal>
</template>

<script setup>
/**
 * 通用确认弹窗组件
 * 功能描述：基于 AppModal 的二次确认弹窗，支持危险操作样式和加载态
 * 依赖组件：AppModal
 */
import AppModal from '@/components/base/AppModal.vue'

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false
  },
  title: {
    type: String,
    default: '确认操作'
  },
  message: {
    type: String,
    default: ''
  },
  confirmText: {
    type: String,
    default: '确认'
  },
  cancelText: {
    type: String,
    default: '取消'
  },
  danger: {
    type: Boolean,
    default: false
  },
  loading: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['update:modelValue', 'confirm', 'cancel'])

const handleConfirm = () => {
  if (props.loading) return
  emit('confirm')
}

const handleCancel = () => {
  if (props.loading) return
  emit('update:modelValue', false)
  emit('cancel')
}
</script>
