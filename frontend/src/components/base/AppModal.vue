<!-- 通用弹窗：遮罩对话框、焦点管理与键盘限制 -->
<template>
  <Teleport to="body">
    <Transition name="modal">
      <div
        v-if="modelValue"
        class="fixed inset-0 z-[90] flex items-center justify-center bg-black/65 p-4 backdrop-blur-sm"
        @click.self="handleBackdropClose"
      >
        <div
          ref="dialogRef"
          class="modal-panel flex max-h-[85vh] w-full flex-col rounded-xl border border-zinc-200 bg-panel shadow-lift focus:outline-none"
          :class="maxWidth"
          role="dialog"
          aria-modal="true"
          :aria-labelledby="title ? titleId : undefined"
          tabindex="-1"
        >
          <header class="flex items-center justify-between border-b border-zinc-100 px-5 py-4">
            <h3 :id="titleId" class="text-base font-semibold text-ink">{{ title }}</h3>
            <button
              type="button"
              class="inline-flex h-8 w-8 items-center justify-center rounded-md text-zinc-400 transition hover:bg-zinc-100 hover:text-zinc-600 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary-500 disabled:cursor-not-allowed disabled:opacity-40"
              aria-label="关闭弹窗"
              :disabled="persistent"
              @click="handleBackdropClose"
            >
              <font-awesome-icon :icon="['fas', 'xmark']" aria-hidden="true" />
            </button>
          </header>

          <div class="flex-1 overflow-y-auto px-5 py-4">
            <slot />
          </div>

          <footer v-if="$slots.footer" class="border-t border-zinc-100 px-5 py-3">
            <slot name="footer" />
          </footer>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
/**
 * 通用弹窗组件
 * 功能描述：遮罩弹窗，支持 ESC/遮罩关闭（可锁定）、body 滚动锁定、焦点陷阱与关闭还原焦点
 */
import { nextTick, onBeforeUnmount, ref, watch } from 'vue'

let modalSeed = 0

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false
  },
  title: {
    type: String,
    default: ''
  },
  maxWidth: {
    type: String,
    default: 'max-w-lg'
  },
  persistent: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['update:modelValue', 'close'])

const dialogRef = ref(null)
const titleId = `app-modal-title-${++modalSeed}`
let previousFocused = null
let hasScrollLock = false
let previousOverflow = ''
let previousPaddingRight = ''

const lockBodyScroll = () => {
  if (hasScrollLock) return
  previousOverflow = document.body.style.overflow
  previousPaddingRight = document.body.style.paddingRight
  // 隐藏滚动条前按实际滚动条宽度补足右侧内边距，避免居中容器横向跳动
  const scrollbarWidth = window.innerWidth - document.documentElement.clientWidth
  if (scrollbarWidth > 0) {
    const computedRight = Number.parseFloat(window.getComputedStyle(document.body).paddingRight) || 0
    document.body.style.paddingRight = `${computedRight + scrollbarWidth}px`
  }
  document.body.style.overflow = 'hidden'
  hasScrollLock = true
}

const unlockBodyScroll = () => {
  if (!hasScrollLock) return
  document.body.style.overflow = previousOverflow
  document.body.style.paddingRight = previousPaddingRight
  hasScrollLock = false
}

const FOCUSABLE_SELECTOR = [
  'a[href]',
  'button:not([disabled])',
  'input:not([disabled]):not([type="hidden"])',
  'select:not([disabled])',
  'textarea:not([disabled])',
  '[tabindex]:not([tabindex="-1"])'
].join(', ')

const getFocusableElements = () => {
  if (!dialogRef.value) return []
  return Array.from(dialogRef.value.querySelectorAll(FOCUSABLE_SELECTOR)).filter(
    (el) => el.offsetParent !== null || el === document.activeElement
  )
}

const handleClose = () => {
  emit('update:modelValue', false)
  emit('close')
}

const handleBackdropClose = () => {
  if (props.persistent) return
  handleClose()
}

const handleKeydown = (event) => {
  if (event.key === 'Escape') {
    if (!props.persistent) handleClose()
    return
  }

  if (event.key !== 'Tab') return
  const focusables = getFocusableElements()
  if (focusables.length === 0) {
    event.preventDefault()
    dialogRef.value?.focus()
    return
  }

  const first = focusables[0]
  const last = focusables[focusables.length - 1]
  const active = document.activeElement
  const inside = dialogRef.value?.contains(active)

  if (event.shiftKey) {
    if (!inside || active === first || active === dialogRef.value) {
      event.preventDefault()
      last.focus()
    }
  } else if (!inside || active === last) {
    event.preventDefault()
    first.focus()
  }
}

const restoreFocus = () => {
  if (previousFocused && document.contains(previousFocused)) {
    previousFocused.focus()
  }
  previousFocused = null
}

watch(
  () => props.modelValue,
  (visible) => {
    if (visible) {
      previousFocused = typeof document.activeElement?.focus === 'function' ? document.activeElement : null
      lockBodyScroll()
      document.addEventListener('keydown', handleKeydown)
      nextTick(() => {
        const firstField = dialogRef.value?.querySelector(
          'input:not([disabled]):not([type="hidden"]), select:not([disabled]), textarea:not([disabled])'
        )
        if (typeof firstField?.focus === 'function') {
          firstField.focus()
        } else {
          dialogRef.value?.focus()
        }
      })
    } else {
      unlockBodyScroll()
      document.removeEventListener('keydown', handleKeydown)
      nextTick(restoreFocus)
    }
  }
)

onBeforeUnmount(() => {
  unlockBodyScroll()
  document.removeEventListener('keydown', handleKeydown)
  restoreFocus()
})
</script>

<style scoped>
.modal-enter-active,
.modal-leave-active {
  transition: opacity 0.28s ease;
}

.modal-enter-active .modal-panel,
.modal-leave-active .modal-panel {
  transition: opacity 0.3s ease, transform 0.38s cubic-bezier(0.22, 1, 0.36, 1), filter 0.3s ease;
}

.modal-enter-from,
.modal-leave-to {
  opacity: 0;
}

.modal-enter-from .modal-panel,
.modal-leave-to .modal-panel {
  opacity: 0;
  transform: translateY(16px) scale(0.97);
  filter: blur(4px);
}
</style>
