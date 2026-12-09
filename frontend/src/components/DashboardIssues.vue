<script setup lang="ts">
/**
 * What a warning of a dashboard figure is about: the uplinks that are down, the ports with a
 * PoE fault, the switches without a current backup. Each entry leads to the switch or port.
 */
import { ArrowRightIcon } from '@heroicons/vue/16/solid'
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import type { RouteLocationRaw } from 'vue-router'
import type { components } from '@/api/schema'
import UiDialog from '@/components/ui/UiDialog.vue'
import UiTime from '@/components/ui/UiTime.vue'

type Issues = components['schemas']['OverviewIssuesOut']
type Issue = components['schemas']['OverviewIssueOut']
export type IssueKind = 'uplinks' | 'poe' | 'backups'

const props = defineProps<{ kind: IssueKind | null; issues: Issues; more: RouteLocationRaw }>()
const open = defineModel<boolean>('open', { required: true })
const { t } = useI18n()

/** the lists shown for a figure, each with its own heading */
const groups = computed(() => {
  const i = props.issues
  if (props.kind === 'uplinks') return [{ key: 'uplinksDown', items: i.uplinks_down }]
  if (props.kind === 'poe') return [{ key: 'poeFaults', items: i.poe_faults }]
  if (props.kind === 'backups')
    return [
      { key: 'backupsFailed', items: i.backups_failed },
      { key: 'backupsStale', items: i.backups_stale },
    ].filter((g) => g.items.length)
  return []
})

function target(issue: Issue): RouteLocationRaw {
  const query: Record<string, string> =
    issue.port_id != null ? { tab: 'ports', port: String(issue.port_id) } : { tab: props.kind === 'backups' ? 'backups' : 'ports' }
  return { name: 'device', params: { id: issue.device_id }, query }
}
</script>

<template>
  <UiDialog v-model:open="open" wide :title="kind ? t(`dashboard.figures.${kind}`) : ''">
    <div class="space-y-6">
      <section v-for="g in groups" :key="g.key">
        <h3 class="mb-2 text-sm font-medium">{{ t(`dashboard.issues.${g.key}`, g.items.length) }}</h3>
        <ul class="divide-y divide-gray-100 rounded-md ring-1 ring-gray-200 dark:divide-white/5 dark:ring-white/10">
          <li v-for="(item, index) in g.items" :key="`${item.device_id}-${item.port_id ?? index}`" class="px-3 py-2 text-sm">
            <RouterLink :to="target(item)" class="link font-medium" @click="open = false">
              {{ item.device_name }}<template v-if="item.port"> · {{ t('dashboard.issues.port') }} {{ item.port }}</template>
            </RouterLink>
            <span v-if="item.description" class="ml-2 text-gray-500 dark:text-gray-400">{{ item.description }}</span>
            <p class="mt-0.5 flex flex-wrap gap-x-4 text-xs text-gray-500 dark:text-gray-400">
              <span v-if="item.neighbor">{{ t('dashboard.issues.neighbor') }}: {{ item.neighbor }}</span>
              <template v-if="g.key === 'uplinksDown'">
                <span v-if="item.at">{{ t('dashboard.issues.downSince') }} <UiTime :value="item.at" /></span>
              </template>
              <template v-else-if="g.key === 'backupsFailed'">
                <span v-if="item.at"><UiTime :value="item.at" /></span>
                <span v-if="item.error" class="text-red-700 dark:text-red-400">{{ item.error }}</span>
              </template>
              <template v-else-if="g.key === 'backupsStale'">
                <span v-if="item.at">{{ t('dashboard.issues.lastBackup') }} <UiTime :value="item.at" /></span>
                <span v-else>{{ t('dashboard.issues.neverBackedUp') }}</span>
              </template>
            </p>
          </li>
        </ul>
      </section>
      <p v-if="!groups.length" class="text-sm text-gray-500">{{ t('dashboard.issues.none') }}</p>
    </div>
    <template #footer>
      <RouterLink :to="more" class="link inline-flex items-center gap-1 text-sm" @click="open = false">
        {{ t(`dashboard.issues.more.${kind ?? 'uplinks'}`) }} <ArrowRightIcon class="size-4" />
      </RouterLink>
    </template>
  </UiDialog>
</template>
