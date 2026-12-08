<script setup lang="ts">
/**
 * Moving the instance: all data as one ZIP file (export) and back in on another server
 * (import). Secrets in the file are encrypted with a passphrase chosen at export.
 */
import { ArrowDownTrayIcon, ArrowUpTrayIcon, ExclamationTriangleIcon } from '@heroicons/vue/20/solid'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import { api, type DataImportPreview } from '@/api/client'
import UiSpinner from '@/components/ui/UiSpinner.vue'
import UiTime from '@/components/ui/UiTime.vue'
import { useConfirm } from '@/composables/useConfirm'
import { useNotify } from '@/composables/useNotify'
import { useAuthStore } from '@/stores/auth'

const MIN_PASSPHRASE = 8
const { t } = useI18n()
const notify = useNotify()
const router = useRouter()
const auth = useAuthStore()
const { confirm } = useConfirm()

// --- Export ---
const exportPassphrase = ref('')
const exportRepeat = ref('')
const withStatistics = ref(false)
const exporting = ref(false)
const exportProblem = computed(() => {
  if (exportPassphrase.value.length < MIN_PASSPHRASE) return t('dataTransfer.passphraseShort', { n: MIN_PASSPHRASE })
  return exportRepeat.value !== exportPassphrase.value ? t('dataTransfer.passphraseMismatch') : ''
})

async function runExport(): Promise<void> {
  if (exportProblem.value) return
  exporting.value = true
  const ok = await notify.run(
    () =>
      api.download('/data/export', { passphrase: exportPassphrase.value, include_statistics: withStatistics.value }, 'cesma-export.zip'),
    t('dataTransfer.exported'),
  )
  exporting.value = false
  if (ok) exportRepeat.value = ''
}

// --- Import: 1. upload and preview, 2. import ---
const file = ref<File | null>(null)
const preview = ref<DataImportPreview | null>(null)
const importPassphrase = ref('')
const uploading = ref(false)
const importing = ref(false)

/** the tables people recognise, in this order; the rest is summed up */
const MAIN_TABLES = ['sites', 'devices', 'ports', 'site_vlans', 'users', 'credential_profiles', 'backups', 'clients', 'audit_log'] as const
const rows = computed(() => Object.values(preview.value?.tables ?? {}).reduce((sum, n) => sum + n, 0))

function pick(event: Event): void {
  file.value = (event.target as HTMLInputElement).files?.[0] ?? null
  preview.value = null
}

async function uploadFile(): Promise<void> {
  if (!file.value) return
  uploading.value = true
  await notify.run(async () => {
    preview.value = await api.upload<DataImportPreview>('/data/import/upload', file.value!)
  })
  uploading.value = false
}

async function runImport(): Promise<void> {
  const p = preview.value
  if (!p || !importPassphrase.value) return
  const ok = await confirm({
    title: t('dataTransfer.importConfirmTitle'),
    message: t('dataTransfer.importConfirm'),
    confirmLabel: t('dataTransfer.importNow'),
    cancelLabel: t('common.cancel'),
    danger: true,
  })
  if (!ok) return
  importing.value = true
  const done = await notify.run(
    () => api.post('/data/import', { upload_id: p.upload_id, passphrase: importPassphrase.value }),
    t('dataTransfer.imported'),
  )
  importing.value = false
  if (!done) return
  // every session was replaced with the imported data: log in again
  await auth.logout()
  await router.push({ name: 'login' })
}
</script>

<template>
  <div class="max-w-3xl space-y-6">
    <div>
      <h1 class="page-title">{{ t('dataTransfer.title') }}</h1>
      <p class="mt-1 text-sm text-gray-600 dark:text-gray-400">{{ t('dataTransfer.intro') }}</p>
    </div>

    <!-- Export -->
    <section class="card space-y-4 p-5">
      <div>
        <h2 class="font-semibold">{{ t('dataTransfer.exportTitle') }}</h2>
        <p class="hint mt-1">{{ t('dataTransfer.exportHint') }}</p>
      </div>
      <form class="space-y-4" @submit.prevent="runExport">
        <div class="grid gap-4 sm:grid-cols-2">
          <div class="field">
            <label class="label" for="dt-pass">{{ t('dataTransfer.passphrase') }}</label>
            <input id="dt-pass" v-model="exportPassphrase" type="password" class="input" autocomplete="new-password" />
          </div>
          <div class="field">
            <label class="label" for="dt-repeat">{{ t('dataTransfer.repeat') }}</label>
            <input id="dt-repeat" v-model="exportRepeat" type="password" class="input" autocomplete="new-password" />
          </div>
        </div>
        <p class="hint">{{ t('dataTransfer.passphraseHint') }}</p>
        <label class="flex items-start gap-2 text-sm">
          <input v-model="withStatistics" type="checkbox" class="mt-0.5 accent-brand-600" />
          <span>
            {{ t('dataTransfer.withStatistics') }}
            <span class="hint block">{{ t('dataTransfer.withStatisticsHint') }}</span>
          </span>
        </label>
        <div class="flex flex-wrap items-center gap-3">
          <button type="submit" class="btn btn-primary" :disabled="exporting || !!exportProblem">
            <UiSpinner v-if="exporting" />
            <ArrowDownTrayIcon v-else class="size-4" />
            {{ t('dataTransfer.exportNow') }}
          </button>
          <span v-if="exportPassphrase && exportProblem" class="text-xs text-gray-500">{{ exportProblem }}</span>
          <span v-if="exporting" class="text-xs text-gray-500">{{ t('dataTransfer.exportRunning') }}</span>
        </div>
      </form>
    </section>

    <!-- Import -->
    <section class="card space-y-4 p-5">
      <div>
        <h2 class="font-semibold">{{ t('dataTransfer.importTitle') }}</h2>
        <p class="hint mt-1">{{ t('dataTransfer.importHint') }}</p>
      </div>
      <div class="flex gap-2 rounded-md bg-red-50 p-3 text-sm text-red-800 dark:bg-red-500/10 dark:text-red-300">
        <ExclamationTriangleIcon class="size-5 shrink-0" />
        {{ t('dataTransfer.importWarning') }}
      </div>

      <div class="flex flex-wrap items-center gap-3">
        <input type="file" accept=".zip,application/zip" class="text-sm" @change="pick" />
        <button type="button" class="btn btn-secondary" :disabled="!file || uploading" @click="uploadFile">
          <UiSpinner v-if="uploading" />
          <ArrowUpTrayIcon v-else class="size-4" />
          {{ t('dataTransfer.check') }}
        </button>
      </div>

      <div v-if="preview" class="space-y-4 rounded-md p-4 ring-1 ring-gray-200 dark:ring-white/10">
        <dl class="grid gap-x-6 gap-y-2 text-sm sm:grid-cols-2">
          <div>
            <dt class="hint">{{ t('dataTransfer.from') }}</dt>
            <dd>cesma-ng {{ preview.app_version }} · {{ preview.created_by }}</dd>
          </div>
          <div>
            <dt class="hint">{{ t('dataTransfer.createdAt') }}</dt>
            <dd><UiTime :value="preview.created_at" /></dd>
          </div>
          <div class="sm:col-span-2">
            <dt class="hint">{{ t('dataTransfer.contents', { rows }) }}</dt>
            <dd class="mt-1 flex flex-wrap gap-1.5">
              <span v-for="name in MAIN_TABLES" :key="name" class="badge badge-gray">
                {{ t(`dataTransfer.tables.${name}`) }}: {{ preview.tables[name] ?? 0 }}
              </span>
              <span class="badge" :class="preview.statistics ? 'badge-blue' : 'badge-gray'">
                {{ preview.statistics ? t('dataTransfer.statisticsIn') : t('dataTransfer.statisticsOut') }}
              </span>
            </dd>
          </div>
        </dl>

        <p v-if="!preview.compatible" class="flex gap-2 rounded-md bg-yellow-50 p-3 text-sm text-yellow-800 dark:bg-yellow-500/10 dark:text-yellow-300">
          <ExclamationTriangleIcon class="size-5 shrink-0" />
          {{ t('dataTransfer.incompatible', { version: preview.app_version }) }}
        </p>
        <form v-else class="flex flex-wrap items-end gap-3" @submit.prevent="runImport">
          <div class="field min-w-64 flex-1">
            <label class="label" for="dt-import-pass">{{ t('dataTransfer.passphrase') }}</label>
            <input id="dt-import-pass" v-model="importPassphrase" type="password" class="input" autocomplete="off" />
          </div>
          <button type="submit" class="btn btn-danger" :disabled="importing || !importPassphrase">
            <UiSpinner v-if="importing" />
            {{ t('dataTransfer.importNow') }}
          </button>
        </form>
      </div>
    </section>

    <section class="card space-y-2 p-5 text-sm">
      <h2 class="font-semibold">{{ t('dataTransfer.cliTitle') }}</h2>
      <p class="hint">{{ t('dataTransfer.cliHint') }}</p>
      <pre class="overflow-auto rounded-md bg-gray-900 p-3 font-mono text-xs text-gray-200">docker compose exec api cesma export /tmp/cesma-export.zip
docker compose cp api:/tmp/cesma-export.zip .

docker compose stop worker
docker compose cp cesma-export.zip api:/tmp/
docker compose exec api cesma import /tmp/cesma-export.zip
docker compose start worker</pre>
    </section>
  </div>
</template>
