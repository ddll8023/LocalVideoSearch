<!-- 资源站设置页：站点列表、启停、测试、增删改、导入导出与目录同步 -->
<template>
  <section class="space-y-6">
    <header class="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
      <div>
        <h1 class="text-2xl font-semibold text-zinc-900">资源站设置</h1>
        <p class="mt-1 text-sm text-zinc-500">管理本机启用的搜索来源和连接状态</p>
      </div>
      <div class="flex flex-wrap items-center gap-2">
        <button
          class="toolbar-button"
          type="button"
          :disabled="resourceStore.loading"
          @click="safeFetchSites"
        >
          <font-awesome-icon
            :icon="resourceStore.loading ? ['fas', 'spinner'] : ['fas', 'rotate']"
            :class="resourceStore.loading ? 'fa-spin' : ''"
            aria-hidden="true"
          />
          <span>刷新</span>
        </button>
        <button
          class="toolbar-button"
          type="button"
          :disabled="resourceStore.catalogSyncing"
          @click="openSyncConfirm"
        >
          <font-awesome-icon
            :icon="resourceStore.catalogSyncing ? ['fas', 'spinner'] : ['fas', 'cloud-arrow-down']"
            :class="resourceStore.catalogSyncing ? 'fa-spin' : ''"
            aria-hidden="true"
          />
          <span>{{ resourceStore.catalogSyncing ? '同步中' : '同步目录' }}</span>
        </button>
        <button class="toolbar-button" type="button" :disabled="exporting" @click="handleExportConfig">
          <font-awesome-icon
            :icon="exporting ? ['fas', 'spinner'] : ['fas', 'file-export']"
            :class="exporting ? 'fa-spin' : ''"
            aria-hidden="true"
          />
          <span>导出配置</span>
        </button>
        <button class="toolbar-button" type="button" :disabled="importing" @click="triggerImportFile">
          <font-awesome-icon
            :icon="importing ? ['fas', 'spinner'] : ['fas', 'file-import']"
            :class="importing ? 'fa-spin' : ''"
            aria-hidden="true"
          />
          <span>导入配置</span>
        </button>
        <input
          ref="importInputRef"
          type="file"
          accept=".json,application/json"
          class="hidden"
          @change="handleImportFileChange"
        />
        <button
          class="toolbar-button"
          type="button"
          :disabled="resourceStore.enabledSites.length === 0 || hasTesting"
          @click="safeTestEnabledSites"
        >
          <font-awesome-icon
            :icon="hasTesting ? ['fas', 'spinner'] : ['fas', 'flask']"
            :class="hasTesting ? 'fa-spin' : ''"
            aria-hidden="true"
          />
          <span>{{ hasTesting ? '测试中' : '测试已启用' }}</span>
        </button>
        <button class="primary-button h-10" type="button" @click="openCreateForm">
          <font-awesome-icon :icon="['fas', 'plus']" aria-hidden="true" />
          <span>新增站点</span>
        </button>
      </div>
    </header>

    <p v-if="catalogStatusError" class="text-sm text-amber-700">
      目录同步状态获取失败（点击刷新重试）
    </p>
    <p v-else class="text-sm text-zinc-500">
      目录 {{ resourceStore.catalogStatus?.catalog_total ?? 0 }} 个
      <span v-if="resourceStore.catalogStatus?.synced_at">
        · 上次同步 {{ resourceStore.catalogStatus.synced_at }}
      </span>
      <span v-else>· 尚未同步</span>
      <span v-if="resourceStore.catalogStatus?.added">
        · 新增 {{ resourceStore.catalogStatus.added }}
      </span>
      <span
        v-if="resourceStore.catalogStatus?.enabled || resourceStore.catalogStatus?.disabled"
      >
        · 站点启用 {{ resourceStore.catalogStatus.enabled }} / 禁用
        {{ resourceStore.catalogStatus.disabled }}
      </span>
    </p>

    <section class="stagger-grid grid gap-3 sm:grid-cols-3" aria-label="站点状态统计筛选">
      <button
        v-for="item in statItems"
        :key="item.label"
        type="button"
        class="surface rounded-lg p-4 text-left transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary-500"
        :class="statusFilter === item.filter ? 'border-primary-500 bg-primary-50/40' : 'hover:border-primary-500/60'"
        :aria-pressed="statusFilter === item.filter"
        @click="statusFilter = item.filter"
      >
        <p class="text-sm text-zinc-500">{{ item.label }}</p>
        <p class="mt-2 text-2xl font-semibold text-zinc-900">{{ item.value }}</p>
      </button>
    </section>

    <AppAlert
      v-if="resourceStore.error"
      :message="resourceStore.error"
      show-retry
      @retry="safeFetchSites"
    />

    <section class="surface surface-static relative z-30 rounded-lg p-4" aria-label="站点筛选与排序">
      <div class="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        <div class="flex flex-1 flex-wrap items-center gap-3">
          <div class="relative w-full sm:max-w-xs">
            <font-awesome-icon
              :icon="['fas', 'filter']"
              class="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-xs text-zinc-400"
              aria-hidden="true"
            />
            <input
              v-model.trim="filterKeyword"
              type="text"
              class="field-input h-10 pl-9 pr-9"
              aria-label="按名称、地址或 ID 过滤站点"
              placeholder="搜索名称、地址或 ID"
            />
            <button
              v-if="filterKeyword"
              type="button"
              class="absolute right-2 top-1/2 inline-flex h-6 w-6 -translate-y-1/2 items-center justify-center rounded text-zinc-400 transition hover:bg-zinc-200/70 hover:text-zinc-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary-500"
              aria-label="清空过滤词"
              title="清空"
              @click="filterKeyword = ''"
            >
              <font-awesome-icon :icon="['fas', 'xmark']" class="text-xs" aria-hidden="true" />
            </button>
          </div>

          <div
            class="inline-flex rounded-lg border border-zinc-200 bg-zinc-50 p-1"
            role="radiogroup"
            aria-label="筛选站点状态"
          >
            <button
              v-for="option in statusOptions"
              :key="option.value"
              type="button"
              role="radio"
              :aria-checked="statusFilter === option.value"
              class="rounded-md px-3 py-1.5 text-xs font-medium transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary-500"
              :class="
                statusFilter === option.value
                  ? 'bg-primary-50 text-primary-700 shadow-line'
                  : 'text-zinc-500 hover:text-zinc-800'
              "
              @click="statusFilter = option.value"
            >
              {{ option.label }}
            </button>
          </div>
        </div>

        <div class="flex flex-wrap items-center justify-between gap-3 lg:justify-end">
          <div
            class="inline-flex rounded-lg border border-zinc-200 bg-zinc-50 p-1"
            role="radiogroup"
            aria-label="选择站点排序方式"
          >
            <button
              v-for="option in sortOptions"
              :key="option.value"
              type="button"
              role="radio"
              :aria-checked="resourceStore.sortMode === option.value"
              class="rounded-md px-3 py-1.5 text-xs font-medium transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary-500"
              :class="
                resourceStore.sortMode === option.value
                  ? 'bg-primary-50 text-primary-700 shadow-line'
                  : 'text-zinc-500 hover:text-zinc-800'
              "
              @click="safeChangeSortMode(option.value)"
            >
              {{ option.label }}
            </button>
          </div>
        </div>
      </div>

      <div
        v-if="hasActiveFilter || !canReorder"
        class="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-zinc-100 pt-2.5 text-xs text-zinc-500"
      >
        <div class="flex items-center gap-3">
          <span v-if="hasActiveFilter">匹配 {{ filteredSites.length }} / {{ resourceStore.sites.length }} 个</span>
          <button
            v-if="hasActiveFilter"
            type="button"
            class="font-medium text-primary-700 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary-500"
            @click="resetFilters"
          >
            重置筛选
          </button>
        </div>
        <span v-if="!canReorder" class="text-zinc-400">
          {{ reorderDisabledReason }}
        </span>
      </div>
    </section>

    <section class="surface surface-static rounded-lg">
      <header class="hidden gap-3 border-b border-zinc-200 px-4 py-3 text-xs font-semibold uppercase text-zinc-500 lg:grid lg:grid-cols-[76px_1fr_80px_220px_minmax(220px,auto)]">
        <span>位次</span>
        <span>站点</span>
        <span class="text-center">状态</span>
        <span>连接测试</span>
        <span class="text-right">操作</span>
      </header>

      <AppLoadingState
        v-if="resourceStore.loading && resourceStore.sites.length === 0"
        :framed="false"
        text="正在加载资源站"
      />

      <AppEmptyState
        v-else-if="resourceStore.sites.length === 0"
        :framed="false"
        :icon="['fas', 'server']"
        title="暂无资源站数据"
        description="资源配置初始化后会显示可用站点"
      />

      <AppEmptyState
        v-else-if="filteredSites.length === 0"
        :framed="false"
        :icon="['fas', 'filter']"
        title="无匹配站点"
        description="没有匹配当前筛选条件的站点"
      >
        <button class="toolbar-button" type="button" @click="resetFilters">重置筛选条件</button>
      </AppEmptyState>

      <article
        v-for="(site, index) in filteredSites"
        :key="site.site_id"
        :draggable="canReorder && activeDragHandleId === site.site_id"
        class="grid grid-cols-[auto_1fr_auto] items-start gap-3 border-b border-zinc-100 px-4 py-4 transition-colors last:border-b-0 lg:grid-cols-[76px_1fr_80px_220px_minmax(220px,auto)] lg:items-center"
        :class="rowDragClasses(site.site_id)"
        @dragstart="handleDragStart(site.site_id, $event)"
        @dragover="handleDragOver(site.site_id, $event)"
        @drop.prevent="handleDrop(site.site_id)"
        @dragend="resetDragState"
      >
        <div class="flex items-center gap-1.5 pt-0.5 lg:pt-0">
          <template v-if="canReorder">
            <span
              class="inline-flex h-7 w-5 cursor-grab items-center justify-center rounded text-zinc-400 transition hover:bg-zinc-100 hover:text-zinc-700 active:cursor-grabbing"
              title="按住拖拽调整顺序"
              aria-hidden="true"
              @mousedown="activeDragHandleId = site.site_id"
              @mouseup="activeDragHandleId = ''"
            >
              <font-awesome-icon :icon="['fas', 'grip-vertical']" class="text-xs" />
            </span>
            <input
              type="number"
              :min="1"
              :max="resourceStore.sites.length"
              class="rank-input h-7 w-11 rounded border border-zinc-200 bg-zinc-100/70 text-center text-xs font-medium text-zinc-700 outline-none transition focus:border-primary-500 focus:ring-1 focus:ring-primary-200"
              :value="editingRankSiteId === site.site_id ? editingRankValue : index + 1"
              :aria-label="`调整站点 ${site.name} 位次（当前第 ${index + 1} 位）`"
              title="输入目标位次按回车跳转，或按上下键微调"
              @focus="startRankEdit(site.site_id, index + 1, $event)"
              @input="editingRankValue = $event.target.value"
              @keydown.enter.prevent="commitRankEdit(site, index, $event)"
              @keydown.up.prevent="nudgeSiteRank(site, -1)"
              @keydown.down.prevent="nudgeSiteRank(site, 1)"
              @keydown.escape.prevent="cancelRankEdit($event)"
              @blur="cancelRankEdit()"
            />
          </template>
          <span
            v-else
            class="inline-flex h-7 min-w-[2.75rem] items-center justify-center rounded border border-zinc-200/70 bg-zinc-50 px-2 text-xs text-zinc-400"
            :title="reorderDisabledReason"
          >
            #{{ index + 1 }}
          </span>
        </div>

        <div class="min-w-0">
          <h2 class="truncate text-sm font-semibold text-zinc-900" :title="site.name">{{ site.name }}</h2>
          <p class="truncate text-xs text-zinc-500" :title="site.base_url">{{ site.base_url }}</p>
          <p class="mt-1 text-xs text-zinc-400">
            超时 {{ site.timeout }}s · 搜索参数 {{ site.search_endpoint }} · 分页 {{ site.page_param }} · 动作 {{ site.action_param }}
          </p>
          <p class="mt-1 text-xs text-zinc-400">
            成功率 {{ formatSuccessRate(site) }} · 请求 {{ formatRequestCount(site) }} 次
          </p>
        </div>

        <span
          class="justify-self-end rounded-md px-2 py-1 text-xs font-semibold lg:justify-self-center"
          :class="site.enabled ? 'bg-primary-50 text-primary-700' : 'bg-zinc-100 text-zinc-500'"
        >
          {{ site.enabled ? '启用' : '禁用' }}
        </span>

        <div class="col-span-3 lg:col-span-1">
          <div
            v-if="resourceStore.testingMap[site.site_id]"
            class="text-sm text-zinc-500"
          >
            <font-awesome-icon :icon="['fas', 'spinner']" class="fa-spin mr-2" aria-hidden="true" />
            测试中
          </div>
          <div v-else-if="resourceStore.testResultMap[site.site_id]" class="text-sm">
            <p :class="resourceStore.testResultMap[site.site_id].success ? 'text-primary-700' : 'text-red-700'">
              <font-awesome-icon
                :icon="resourceStore.testResultMap[site.site_id].success ? ['fas', 'circle-check'] : ['fas', 'ban']"
                class="mr-2"
                aria-hidden="true"
              />
              {{ resourceStore.testResultMap[site.site_id].message }}
            </p>
            <p
              v-if="!resourceStore.testResultMap[site.site_id].success && resourceStore.testResultMap[site.site_id].error"
              class="mt-0.5 break-words text-xs text-red-500"
            >
              {{ resourceStore.testResultMap[site.site_id].error }}
            </p>
            <p class="mt-1 text-xs text-zinc-400">
              {{ formatDuration(resourceStore.testResultMap[site.site_id].elapsed_ms) }}
            </p>
          </div>
          <div v-else class="text-sm text-zinc-400">未测试</div>
        </div>

        <div class="col-span-3 flex flex-wrap items-center justify-end gap-2 lg:col-span-1 lg:flex-nowrap">
          <button
            class="row-action-button"
            type="button"
            :title="site.enabled ? '禁用该站点' : '启用该站点'"
            :disabled="resourceStore.togglingMap[site.site_id]"
            @click="safeToggleSite(site)"
          >
            <font-awesome-icon
              v-if="resourceStore.togglingMap[site.site_id]"
              :icon="['fas', 'spinner']"
              class="fa-spin"
              aria-hidden="true"
            />
            <span>{{ site.enabled ? '禁用' : '启用' }}</span>
          </button>
          <button
            class="row-action-button"
            type="button"
            title="测试连接"
            :disabled="resourceStore.testingMap[site.site_id]"
            @click="safeTestSite(site.site_id)"
          >
            <font-awesome-icon
              v-if="resourceStore.testingMap[site.site_id]"
              :icon="['fas', 'spinner']"
              class="fa-spin"
              aria-hidden="true"
            />
            <span>{{ resourceStore.testingMap[site.site_id] ? '测试中' : '测试' }}</span>
          </button>
          <button
            class="row-action-button w-9 px-0"
            type="button"
            aria-label="编辑站点"
            title="编辑站点"
            @click="openEditForm(site)"
          >
            <font-awesome-icon :icon="['fas', 'pen']" aria-hidden="true" />
          </button>
          <button
            class="row-action-button w-9 px-0 hover:border-red-500 hover:text-red-600"
            type="button"
            aria-label="删除站点"
            title="删除站点"
            @click="openDeleteConfirm(site)"
          >
            <font-awesome-icon :icon="['fas', 'trash']" aria-hidden="true" />
          </button>
        </div>
      </article>
    </section>

    <AppModal
      v-model="formVisible"
      :title="formMode === 'create' ? '新增站点' : '编辑站点'"
      :persistent="submitting"
      max-width="max-w-xl"
    >
      <form id="site-form" class="grid gap-4 sm:grid-cols-2" novalidate @submit.prevent="handleSubmitForm">
        <label class="block">
          <span class="mb-1.5 block text-sm font-medium text-zinc-700">
            站点 ID <span class="text-red-500" aria-hidden="true">*</span>
          </span>
          <input
            id="site-field-siteId"
            v-model.trim="siteForm.siteId"
            type="text"
            class="field-input h-10 disabled:cursor-not-allowed disabled:bg-zinc-100 disabled:text-zinc-500"
            :class="{ 'border-red-500 focus:border-red-500': formErrors.siteId }"
            placeholder="如 my_site"
            :disabled="formMode === 'edit'"
            :aria-invalid="Boolean(formErrors.siteId)"
            :aria-describedby="formErrors.siteId ? 'error-siteId' : undefined"
            @input="clearFieldError('siteId')"
          />
          <p v-if="formErrors.siteId" id="error-siteId" class="mt-1 text-xs text-red-600" role="alert">
            {{ formErrors.siteId }}
          </p>
        </label>
        <label class="block">
          <span class="mb-1.5 block text-sm font-medium text-zinc-700">
            站点名称 <span class="text-red-500" aria-hidden="true">*</span>
          </span>
          <input
            id="site-field-name"
            v-model.trim="siteForm.name"
            type="text"
            class="field-input h-10"
            :class="{ 'border-red-500 focus:border-red-500': formErrors.name }"
            placeholder="如 某某资源站"
            :aria-invalid="Boolean(formErrors.name)"
            :aria-describedby="formErrors.name ? 'error-name' : undefined"
            @input="clearFieldError('name')"
          />
          <p v-if="formErrors.name" id="error-name" class="mt-1 text-xs text-red-600" role="alert">
            {{ formErrors.name }}
          </p>
        </label>
        <label class="block sm:col-span-2">
          <span class="mb-1.5 block text-sm font-medium text-zinc-700">
            接口地址 <span class="text-red-500" aria-hidden="true">*</span>
          </span>
          <input
            id="site-field-baseUrl"
            v-model.trim="siteForm.baseUrl"
            type="text"
            class="field-input h-10"
            :class="{ 'border-red-500 focus:border-red-500': formErrors.baseUrl }"
            placeholder="如 https://example.com/api.php/provide/vod/"
            :aria-invalid="Boolean(formErrors.baseUrl)"
            :aria-describedby="formErrors.baseUrl ? 'error-baseUrl' : undefined"
            @input="clearFieldError('baseUrl')"
          />
          <p v-if="formErrors.baseUrl" id="error-baseUrl" class="mt-1 text-xs text-red-600" role="alert">
            {{ formErrors.baseUrl }}
          </p>
        </label>
        <label class="block">
          <span class="mb-1.5 block text-sm font-medium text-zinc-700">
            超时（秒，1-120） <span class="text-red-500" aria-hidden="true">*</span>
          </span>
          <input
            id="site-field-timeout"
            v-model="siteForm.timeout"
            type="number"
            min="1"
            max="120"
            class="field-input h-10"
            :class="{ 'border-red-500 focus:border-red-500': formErrors.timeout }"
            :aria-invalid="Boolean(formErrors.timeout)"
            :aria-describedby="formErrors.timeout ? 'error-timeout' : undefined"
            @input="clearFieldError('timeout')"
          />
          <p v-if="formErrors.timeout" id="error-timeout" class="mt-1 text-xs text-red-600" role="alert">
            {{ formErrors.timeout }}
          </p>
        </label>
        <label class="block">
          <span class="mb-1.5 block text-sm font-medium text-zinc-700">
            搜索参数名 <span class="text-red-500" aria-hidden="true">*</span>
          </span>
          <input
            id="site-field-searchEndpoint"
            v-model.trim="siteForm.searchEndpoint"
            type="text"
            class="field-input h-10"
            :class="{ 'border-red-500 focus:border-red-500': formErrors.searchEndpoint }"
            placeholder="如 wd"
            :aria-invalid="Boolean(formErrors.searchEndpoint)"
            :aria-describedby="formErrors.searchEndpoint ? 'error-searchEndpoint' : undefined"
            @input="clearFieldError('searchEndpoint')"
          />
          <p v-if="formErrors.searchEndpoint" id="error-searchEndpoint" class="mt-1 text-xs text-red-600" role="alert">
            {{ formErrors.searchEndpoint }}
          </p>
        </label>
        <label class="block">
          <span class="mb-1.5 block text-sm font-medium text-zinc-700">
            分页参数 <span class="text-red-500" aria-hidden="true">*</span>
          </span>
          <input
            id="site-field-pageParam"
            v-model.trim="siteForm.pageParam"
            type="text"
            class="field-input h-10"
            :class="{ 'border-red-500 focus:border-red-500': formErrors.pageParam }"
            placeholder="如 pg"
            :aria-invalid="Boolean(formErrors.pageParam)"
            :aria-describedby="formErrors.pageParam ? 'error-pageParam' : undefined"
            @input="clearFieldError('pageParam')"
          />
          <p v-if="formErrors.pageParam" id="error-pageParam" class="mt-1 text-xs text-red-600" role="alert">
            {{ formErrors.pageParam }}
          </p>
        </label>
        <label class="block">
          <span class="mb-1.5 block text-sm font-medium text-zinc-700">
            动作参数 <span class="text-red-500" aria-hidden="true">*</span>
          </span>
          <input
            id="site-field-actionParam"
            v-model.trim="siteForm.actionParam"
            type="text"
            class="field-input h-10"
            :class="{ 'border-red-500 focus:border-red-500': formErrors.actionParam }"
            placeholder="如 ac"
            :aria-invalid="Boolean(formErrors.actionParam)"
            :aria-describedby="formErrors.actionParam ? 'error-actionParam' : undefined"
            @input="clearFieldError('actionParam')"
          />
          <p v-if="formErrors.actionParam" id="error-actionParam" class="mt-1 text-xs text-red-600" role="alert">
            {{ formErrors.actionParam }}
          </p>
        </label>
        <label class="flex items-center gap-2 sm:col-span-2">
          <input
            v-model="siteForm.enabled"
            type="checkbox"
            class="h-4 w-4 rounded border-zinc-300 text-primary-600 focus:ring-primary-500"
          />
          <span class="text-sm text-zinc-700">启用该站点</span>
        </label>
      </form>

      <template #footer>
        <div class="flex justify-end gap-2">
          <button class="toolbar-button" type="button" :disabled="submitting" @click="formVisible = false">取消</button>
          <button class="primary-button h-10" type="submit" form="site-form" :disabled="submitting">
            <font-awesome-icon v-if="submitting" :icon="['fas', 'spinner']" class="fa-spin" aria-hidden="true" />
            <span>{{ formMode === 'create' ? '创建' : '保存' }}</span>
          </button>
        </div>
      </template>
    </AppModal>

    <AppConfirm
      v-model="deleteConfirmVisible"
      title="删除资源站"
      :message="`确定删除站点「${deleteTarget?.name || ''}」吗？删除后不可恢复。`"
      confirm-text="删除"
      danger
      :loading="deleting"
      @confirm="handleConfirmDelete"
    />

    <AppConfirm
      v-model="importConfirmVisible"
      title="导入站点配置"
      :message="`导入将整体覆盖现有 ${resourceStore.sites.length} 个站点配置，替换为文件中的 ${pendingImportSites.length} 个站点，是否继续？`"
      confirm-text="确认覆盖导入"
      danger
      :loading="importing"
      @confirm="handleConfirmImport"
      @cancel="handleCancelImport"
    />

    <AppConfirm
      v-model="syncConfirmVisible"
      title="同步资源站目录"
      message="目录同步会重新探测所有站点，并根据探测结果重置现有站点的启用/禁用状态，是否立即同步？"
      confirm-text="开始同步"
      :loading="resourceStore.catalogSyncing"
      @confirm="handleConfirmSync"
    />
  </section>
</template>

<script setup>
/**
 * 资源站设置页
 * 功能描述：展示资源站列表、统计、启停切换、连接测试、关键词/状态筛选、全局排序、拖拽与位次调序、增删改和配置导入导出
 * 依赖组件：AppAlert、AppConfirm、AppEmptyState、AppLoadingState、AppModal
 */
// 1. Vue 官方 API
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'

// 2. Pinia Store
import { useResourceStore } from '@/stores/resources'
import { useToastStore } from '@/stores/toast'

// 3. 工具函数
import { formatDuration } from '@/utils/format'

// 4. API 接口定义
import { exportResourceConfig, importResourceConfig } from '@/api/resources'
import { getSitePerformance } from '@/api/monitor'

// 5. 子组件导入
import AppAlert from '@/components/base/AppAlert.vue'
import AppConfirm from '@/components/base/AppConfirm.vue'
import AppEmptyState from '@/components/base/AppEmptyState.vue'
import AppLoadingState from '@/components/base/AppLoadingState.vue'
import AppModal from '@/components/base/AppModal.vue'

const REORDER_DEBOUNCE_MS = 350

const resourceStore = useResourceStore()
const toastStore = useToastStore()

const statItems = computed(() => [
  { label: '资源站总数', value: resourceStore.stats.total, filter: 'all' },
  { label: '已启用', value: resourceStore.stats.enabled, filter: 'enabled' },
  { label: '已禁用', value: resourceStore.stats.disabled, filter: 'disabled' }
])
const hasTesting = computed(() => Object.values(resourceStore.testingMap).some(Boolean))

const statusOptions = [
  { label: '全部', value: 'all' },
  { label: '已启用', value: 'enabled' },
  { label: '已禁用', value: 'disabled' }
]
const sortOptions = [
  { label: '手动排序', value: 'manual' },
  { label: '按成功率', value: 'auto' }
]

// 名称/地址/ID 与状态过滤（纯本地过滤，不发请求）
const filterKeyword = ref('')
const statusFilter = ref('all')
const hasActiveFilter = computed(() => Boolean(filterKeyword.value) || statusFilter.value !== 'all')
const filteredSites = computed(() => {
  const keyword = filterKeyword.value.toLowerCase()
  return resourceStore.sites.filter((site) => {
    if (keyword) {
      const haystacks = [site.name, site.base_url, site.site_id]
      if (!haystacks.some((value) => (value || '').toLowerCase().includes(keyword))) {
        return false
      }
    }
    if (statusFilter.value === 'enabled') return Boolean(site.enabled)
    if (statusFilter.value === 'disabled') return !site.enabled
    return true
  })
})

const performanceMap = ref({})
const catalogStatusError = ref(false)
const canReorder = computed(
  () =>
    resourceStore.sortMode === 'manual' &&
    statusFilter.value === 'all' &&
    !filterKeyword.value
)
const reorderDisabledReason = computed(() => {
  if (resourceStore.sortMode !== 'manual') return '当前为按成功率排序，切回手动排序可拖拽或输入位次调序'
  if (statusFilter.value !== 'all' || filterKeyword.value) return '筛选状态下已锁定顺序，清空筛选后可调序'
  return ''
})

// 顺序调整防抖、拖拽与位次编辑状态
let reorderTimer = null
let pendingReorderSnapshot = null
const activeDragHandleId = ref('')
const dragSiteId = ref('')
const dropTargetSiteId = ref('')
const dropPosition = ref('before')
const editingRankSiteId = ref(null)
const editingRankValue = ref('')

// 新增/编辑表单状态
const formVisible = ref(false)
const formMode = ref('create')
const submitting = ref(false)
const siteForm = ref(createEmptyForm())
const formErrors = ref({})

// 确认弹窗状态（删除 / 导入 / 目录同步）
const deleteConfirmVisible = ref(false)
const deleteTarget = ref(null)
const deleting = ref(false)
const importConfirmVisible = ref(false)
const pendingImportSites = ref([])
const syncConfirmVisible = ref(false)

// 导入导出状态
const importInputRef = ref(null)
const importing = ref(false)
const exporting = ref(false)

onMounted(() => {
  safeFetchSites()
  safeFetchCatalogStatus()
})

onBeforeUnmount(() => {
  if (reorderTimer) {
    flushReorder()
  }
})

function createEmptyForm() {
  return {
    siteId: '',
    name: '',
    baseUrl: '',
    timeout: 15,
    searchEndpoint: 'wd',
    pageParam: 'pg',
    actionParam: 'ac',
    enabled: true
  }
}

const resetFilters = () => {
  filterKeyword.value = ''
  statusFilter.value = 'all'
}

const fetchPerformance = async () => {
  try {
    const response = await getSitePerformance({ hours: 72 })
    const lists = response.data?.lists || []
    performanceMap.value = Object.fromEntries(
      lists.map((item) => [item.site, item])
    )
  } catch {
    performanceMap.value = {}
  }
}

const safeFetchSites = async () => {
  if (reorderTimer) {
    await flushReorder()
  }
  try {
    await Promise.all([resourceStore.fetchSites(), fetchPerformance()])
  } catch {
    // 错误状态由 Store 统一维护。
  }
}

const formatSuccessRate = (site) => {
  const item = performanceMap.value[site.name]
  return item && item.request_count > 0 ? `${item.success_rate}%` : '暂无'
}

const formatRequestCount = (site) => performanceMap.value[site.name]?.request_count ?? 0

const flushReorder = async () => {
  if (reorderTimer) {
    clearTimeout(reorderTimer)
    reorderTimer = null
  }
  if (!pendingReorderSnapshot) return

  const rollbackOrder = pendingReorderSnapshot
  const targetOrder = resourceStore.sites.map((item) => item.site_id)
  pendingReorderSnapshot = null

  try {
    await resourceStore.reorderSites(targetOrder, { refresh: false })
    toastStore.success('站点顺序已保存')
  } catch (reorderError) {
    resourceStore.applyLocalOrder(rollbackOrder)
    toastStore.error(reorderError.message)
  }
}

const scheduleReorder = (nextSiteIds) => {
  if (!pendingReorderSnapshot) {
    pendingReorderSnapshot = resourceStore.sites.map((item) => item.site_id)
  }
  resourceStore.applyLocalOrder(nextSiteIds)
  if (reorderTimer) {
    clearTimeout(reorderTimer)
  }
  reorderTimer = setTimeout(() => {
    flushReorder()
  }, REORDER_DEBOUNCE_MS)
}

const moveSiteToIndex = (fromIndex, toIndex) => {
  const siteIds = resourceStore.sites.map((item) => item.site_id)
  if (fromIndex < 0 || toIndex < 0 || fromIndex >= siteIds.length || toIndex >= siteIds.length) {
    return false
  }
  if (fromIndex === toIndex) return false
  const [moved] = siteIds.splice(fromIndex, 1)
  siteIds.splice(toIndex, 0, moved)
  scheduleReorder(siteIds)
  return true
}

const rowDragClasses = (siteId) => {
  if (dragSiteId.value === siteId) {
    return 'bg-zinc-50/70 opacity-50'
  }
  if (dropTargetSiteId.value === siteId) {
    return dropPosition.value === 'before'
      ? 'border-t-2 border-t-primary-500 bg-primary-50/20'
      : 'border-b-2 border-b-primary-500 bg-primary-50/20'
  }
  return ''
}

const handleDragStart = (siteId, event) => {
  if (!canReorder.value || activeDragHandleId.value !== siteId) {
    event.preventDefault()
    return
  }
  dragSiteId.value = siteId
  if (event.dataTransfer) {
    event.dataTransfer.effectAllowed = 'move'
    event.dataTransfer.setData('text/plain', siteId)
  }
}

const handleDragOver = (targetSiteId, event) => {
  if (!canReorder.value || !dragSiteId.value) return
  event.preventDefault()
  if (event.dataTransfer) {
    event.dataTransfer.dropEffect = 'move'
  }
  if (targetSiteId === dragSiteId.value) {
    dropTargetSiteId.value = ''
    return
  }
  const rect = event.currentTarget.getBoundingClientRect()
  dropTargetSiteId.value = targetSiteId
  dropPosition.value = event.clientY < rect.top + rect.height / 2 ? 'before' : 'after'
}

const handleDrop = (targetSiteId) => {
  if (!canReorder.value || !dragSiteId.value || dragSiteId.value === targetSiteId) {
    resetDragState()
    return
  }
  const siteIds = resourceStore.sites.map((item) => item.site_id)
  const fromIndex = siteIds.indexOf(dragSiteId.value)
  const targetIndex = siteIds.indexOf(targetSiteId)
  if (fromIndex >= 0 && targetIndex >= 0) {
    const rawInsert = dropPosition.value === 'before' ? targetIndex : targetIndex + 1
    const finalIndex = fromIndex < rawInsert ? rawInsert - 1 : rawInsert
    moveSiteToIndex(fromIndex, finalIndex)
  }
  resetDragState()
}

const resetDragState = () => {
  activeDragHandleId.value = ''
  dragSiteId.value = ''
  dropTargetSiteId.value = ''
}

const startRankEdit = (siteId, currentRank, event) => {
  editingRankSiteId.value = siteId
  editingRankValue.value = String(currentRank)
  nextTick(() => {
    event?.target?.select?.()
  })
}

const cancelRankEdit = (event) => {
  editingRankSiteId.value = null
  editingRankValue.value = ''
  event?.target?.blur?.()
}

const commitRankEdit = (site, currentIndex, event) => {
  if (!canReorder.value) {
    cancelRankEdit(event)
    return
  }
  const parsed = Number.parseInt(editingRankValue.value, 10)
  if (!Number.isFinite(parsed)) {
    cancelRankEdit(event)
    return
  }
  const targetIndex = Math.min(Math.max(parsed, 1), resourceStore.sites.length) - 1
  moveSiteToIndex(currentIndex, targetIndex)
  cancelRankEdit(event)
}

const nudgeSiteRank = (site, offset) => {
  if (!canReorder.value) return
  const index = resourceStore.sites.findIndex((item) => item.site_id === site.site_id)
  const targetIndex = index + offset
  if (moveSiteToIndex(index, targetIndex)) {
    editingRankSiteId.value = site.site_id
    editingRankValue.value = String(targetIndex + 1)
  }
}

const safeChangeSortMode = async (mode) => {
  if (mode === resourceStore.sortMode) return
  if (reorderTimer) {
    await flushReorder()
  }
  try {
    await resourceStore.changeSortMode(mode)
    toastStore.success(mode === 'auto' ? '已切换为按成功率排序' : '已切换为手动排序')
  } catch (sortError) {
    toastStore.error(sortError.message)
  }
}

const safeToggleSite = async (site) => {
  const prevEnabled = Boolean(site.enabled)
  try {
    await resourceStore.toggleSite(site.site_id)
    const actionLabel = prevEnabled ? '已禁用' : '已启用'
    if (resourceStore.sortMode === 'auto') {
      toastStore.success(`${actionLabel}「${site.name}」，已按成功率重排位置`)
    } else {
      toastStore.success(`${actionLabel}「${site.name}」`)
    }
  } catch (toggleError) {
    toastStore.error(toggleError.message)
  }
}

const safeTestSite = async (siteId) => {
  try {
    await resourceStore.testSite(siteId)
  } catch {
    // 失败结果已写入测试结果列展示。
  }
}

const safeFetchCatalogStatus = async () => {
  catalogStatusError.value = false
  try {
    await resourceStore.fetchCatalogStatus()
  } catch {
    catalogStatusError.value = true
  }
}

const openSyncConfirm = () => {
  syncConfirmVisible.value = true
}

const handleConfirmSync = async () => {
  if (reorderTimer) {
    await flushReorder()
  }
  try {
    const summary = await resourceStore.syncCatalog()
    syncConfirmVisible.value = false
    resourceStore.clearTestResults()
    const parts = [
      `新增 ${summary?.added ?? 0}`,
      `启用 ${summary?.enabled ?? 0}`,
      `禁用 ${summary?.disabled ?? 0}`
    ]
    if (summary?.url_updated) {
      parts.push(`修正地址 ${summary.url_updated}`)
    }
    toastStore.success(`目录同步完成：${parts.join('，')}`)
    await Promise.all([safeFetchCatalogStatus(), fetchPerformance()])
  } catch (syncError) {
    toastStore.error(syncError.message)
  }
}

const safeTestEnabledSites = async () => {
  try {
    const summary = await resourceStore.testEnabledSites()
    toastStore.success(
      `批量测试完成：成功 ${summary?.success_count ?? 0} / 共 ${summary?.total ?? 0}`
    )
  } catch (testError) {
    toastStore.error(testError.message)
  }
}

// ---------- 新增 / 编辑 ----------

const openCreateForm = () => {
  formMode.value = 'create'
  siteForm.value = createEmptyForm()
  formErrors.value = {}
  formVisible.value = true
}

const openEditForm = (site) => {
  formMode.value = 'edit'
  siteForm.value = {
    siteId: site.site_id,
    name: site.name,
    baseUrl: site.base_url,
    timeout: site.timeout,
    searchEndpoint: site.search_endpoint,
    pageParam: site.page_param,
    actionParam: site.action_param,
    enabled: Boolean(site.enabled)
  }
  formErrors.value = {}
  formVisible.value = true
}

const clearFieldError = (field) => {
  if (formErrors.value[field]) {
    const next = { ...formErrors.value }
    delete next[field]
    formErrors.value = next
  }
}

/**
 * 表单内联校验：所有文本配置项非空，timeout 为 1-120 的整数或数字
 * @returns {boolean} 是否通过
 */
const validateSiteForm = () => {
  const form = siteForm.value
  const errors = {}
  if (!form.siteId) errors.siteId = '请输入站点 ID'
  if (!form.name) errors.name = '请输入站点名称'
  if (!form.baseUrl) errors.baseUrl = '请输入接口地址'

  const timeoutValue = Number(form.timeout)
  if (!Number.isFinite(timeoutValue) || timeoutValue < 1 || timeoutValue > 120) {
    errors.timeout = '超时时间必须在 1-120 秒之间'
  }

  if (!form.searchEndpoint) errors.searchEndpoint = '请输入搜索参数名（如 wd）'
  if (!form.pageParam) errors.pageParam = '请输入分页参数（如 pg）'
  if (!form.actionParam) errors.actionParam = '请输入动作参数（如 ac）'

  formErrors.value = errors
  const firstInvalidKey = Object.keys(errors)[0]
  if (firstInvalidKey) {
    nextTick(() => {
      document.getElementById(`site-field-${firstInvalidKey}`)?.focus()
    })
    return false
  }
  return true
}

const handleSubmitForm = async () => {
  if (submitting.value) return
  if (!validateSiteForm()) return

  const form = siteForm.value
  const payload = {
    name: form.name,
    base_url: form.baseUrl,
    enabled: form.enabled,
    timeout: Number(form.timeout),
    search_endpoint: form.searchEndpoint,
    page_param: form.pageParam,
    action_param: form.actionParam
  }

  submitting.value = true
  try {
    if (formMode.value === 'create') {
      await resourceStore.createSite({ site_id: form.siteId, ...payload })
      toastStore.success(`已创建站点「${form.name}」`)
    } else {
      await resourceStore.updateSite(form.siteId, payload)
      toastStore.success(`已保存站点「${form.name}」`)
    }
    formVisible.value = false
  } catch (submitError) {
    toastStore.error(submitError.message)
  } finally {
    submitting.value = false
  }
}

// ---------- 删除 ----------

const openDeleteConfirm = (site) => {
  deleteTarget.value = site
  deleteConfirmVisible.value = true
}

const handleConfirmDelete = async () => {
  if (!deleteTarget.value || deleting.value) return
  deleting.value = true
  try {
    await resourceStore.deleteSite(deleteTarget.value.site_id)
    toastStore.success(`已删除站点「${deleteTarget.value.name}」`)
    deleteConfirmVisible.value = false
  } catch (deleteError) {
    toastStore.error(deleteError.message)
  } finally {
    deleting.value = false
  }
}

// ---------- 导出 / 导入 ----------

const handleExportConfig = async () => {
  exporting.value = true
  try {
    const response = await exportResourceConfig()
    const sites = response.data?.sites || []
    const blob = new Blob([JSON.stringify({ sites }, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = 'resource_sites_export.json'
    link.click()
    URL.revokeObjectURL(url)
    toastStore.success(`已导出 ${sites.length} 个站点配置`)
  } catch (exportError) {
    toastStore.error(exportError.message)
  } finally {
    exporting.value = false
  }
}

const triggerImportFile = () => {
  importInputRef.value?.click()
}

const handleImportFileChange = async (event) => {
  const input = event.target
  const file = input.files?.[0]
  if (!file) return

  let sitesData
  try {
    const parsed = JSON.parse(await file.text())
    if (!Array.isArray(parsed?.sites) || parsed.sites.length === 0) {
      throw new Error('缺少有效的 sites 数组')
    }
    sitesData = parsed.sites
  } catch {
    toastStore.error('配置文件解析失败：需要包含非空 sites 数组的 JSON 文件')
    input.value = ''
    return
  }

  input.value = ''
  pendingImportSites.value = sitesData
  importConfirmVisible.value = true
}

const handleConfirmImport = async () => {
  if (pendingImportSites.value.length === 0 || importing.value) return
  if (reorderTimer) {
    clearTimeout(reorderTimer)
    reorderTimer = null
    pendingReorderSnapshot = null
  }
  importing.value = true
  try {
    const response = await importResourceConfig(pendingImportSites.value)
    toastStore.success(
      response.data?.message || `成功导入 ${response.data?.imported_count ?? pendingImportSites.value.length} 个站点`
    )
    importConfirmVisible.value = false
    pendingImportSites.value = []
    resourceStore.clearTestResults()
    await safeFetchSites()
  } catch (importError) {
    toastStore.error(importError.message)
  } finally {
    importing.value = false
  }
}

const handleCancelImport = () => {
  pendingImportSites.value = []
}
</script>

<style scoped>
.rank-input::-webkit-inner-spin-button,
.rank-input::-webkit-outer-spin-button {
  -webkit-appearance: none;
  margin: 0;
}

.rank-input {
  -moz-appearance: textfield;
}
</style>
