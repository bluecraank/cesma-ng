<script setup lang="ts">
import type { RouteLocationRaw } from 'vue-router'
import { BoltIcon, FunnelIcon, LinkIcon, ChevronDownIcon, ChevronRightIcon, MagnifyingGlassIcon, PauseCircleIcon, PencilSquareIcon, PlayCircleIcon, XMarkIcon } from '@heroicons/vue/20/solid'
import { computed, nextTick, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { api, type DeviceVlan, type FdbEntry, type Job, type Port } from '@/api/client'
import PortEditDialog from './PortEditDialog.vue'
import UiColumnMenu from '@/components/ui/UiColumnMenu.vue'
import UiCsvButton from '@/components/ui/UiCsvButton.vue'
import UiSortTh from '@/components/ui/UiSortTh.vue'
import { useColumns } from '@/composables/useColumns'
import { useConfirm } from '@/composables/useConfirm'
import { useNotify } from '@/composables/useNotify'
import { useTableSort } from '@/composables/useTableSort'
import TrafficChart from './TrafficChart.vue'
import type { components } from '@/api/schema'
import { textColumnMatcher, vlanColumnMatcher } from '@/utils/columnFilter'
import { csvDate, downloadCsv } from '@/utils/csv'
import { formatDateTime } from '@/utils/format'
import { shortVendor } from '@/utils/vendor'
import UiTime from '@/components/ui/UiTime.vue'
import { useQueryFlag, useQueryParam } from '@/composables/useQueryState'
import { useJobsStore } from '@/stores/jobs'

const props = defineProps<{
  deviceId: number
  siteId: number
  /** for the name of the CSV file */
  deviceName?: string
  ports: Port[]
  vlans: DeviceVlan[]
  canEdit: boolean
  /** scroll to this port, open and highlight it */
  focusPortId?: number | null
  /** also open the edit dialog (VLANs etc.) for the focused port */
  editFocused?: boolean
}>()
const emit = defineEmits<{ changed: [] }>()
const { t, locale } = useI18n()

const search = useQueryParam('q')
const onlyUp = useQueryFlag('up')
const onlyUplinks = useQueryFlag('uplinks')
const expanded = ref<number | null>(null)
const macs = ref<FdbEntry[]>([])
const stats = ref<components['schemas']['PortStatsOut'] | null>(null)
const history = ref<components['schemas']['PortHistoryOut'] | null>(null)
const selected = ref<Set<number>>(new Set())
const editOpen = ref(false)
const editPorts = ref<Port[]>([])

// Shift-click selects the range from the last clicked port (in the visible order).
let anchor: number | null = null
function toggleSelect(id: number, event: MouseEvent): void {
  const next = new Set(selected.value)
  const ids = rows.value.map((p) => p.id)
  if (event.shiftKey && anchor !== null && ids.includes(anchor)) {
    const from = Math.min(ids.indexOf(anchor), ids.indexOf(id))
    const to = Math.max(ids.indexOf(anchor), ids.indexOf(id))
    // The range gets the state of the last clicked port (select or deselect).
    const select = selected.value.has(anchor)
    for (const rangeId of ids.slice(from, to + 1)) {
      if (select) next.add(rangeId)
      else next.delete(rangeId)
    }
  } else if (next.has(id)) next.delete(id)
  else next.add(id)
  anchor = id
  selected.value = next
}

const selectedPorts = computed(() => props.ports.filter((p) => selected.value.has(p.id)))

// Jump to a port: reset the filters, open it and scroll it into the middle of the screen.
const highlighted = ref<number | null>(null)
watch(
  () => [props.focusPortId, props.ports.length] as const,
  async ([id]) => {
    const port = props.ports.find((p) => p.id === id)
    if (!port || highlighted.value === port.id) return
    search.value = ''
    onlyUp.value = false
    onlyUplinks.value = false
    highlighted.value = port.id
    void toggle(port)
    if (props.editFocused && props.canEdit) edit([port])
    await nextTick()
    document.getElementById(`port-${port.id}`)?.scrollIntoView({ block: 'center', behavior: 'smooth' })
  },
  { immediate: true },
)

function toggleAll(): void {
  selected.value = selected.value.size === rows.value.length ? new Set() : new Set(rows.value.map((p) => p.id))
}

function edit(ports: Port[]): void {
  editPorts.value = ports
  editOpen.value = true
}

function onApplied(): void {
  selected.value = new Set()
  emit('changed')
}

const { confirm } = useConfirm()
const notify = useNotify()
const jobs = useJobsStore()
const switching = ref(false)

/** Switch the selected ports on or off right away (after a confirmation), without the dialog. */
async function setEnabled(on: boolean): Promise<void> {
  const ports = selectedPorts.value
  const uplinks = ports.filter((p) => p.is_uplink).map((p) => p.name)
  const message = [
    t(on ? 'change.enableConfirm' : 'change.disableConfirm', { ports: ports.map((p) => p.name).join(', ') }),
    !on && uplinks.length ? t('change.disableUplink', { ports: uplinks.join(', ') }) : '',
  ]
  const ok = await confirm({
    title: t(on ? 'change.enableTitle' : 'change.disableTitle', ports.length),
    message: message.filter(Boolean).join(' '),
    confirmLabel: t(on ? 'change.enable' : 'change.disable'),
    cancelLabel: t('common.cancel'),
    danger: !on,
  })
  if (!ok) return
  switching.value = true
  const done = await notify.run(async () => {
    jobs.track(await api.post<Job>(`/devices/${props.deviceId}/ports/jobs`, { port_ids: ports.map((p) => p.id), enabled: on }))
  })
  switching.value = false
  if (done) onApplied()
}

// --- Filter per column (in the URL, e.g. ?f_untagged=555) ---
const colFilter = reactive({
  name: useQueryParam('f_port'),
  status: useQueryParam('f_status'), // "" | up | down | disabled
  description: useQueryParam('f_desc'),
  untagged: useQueryParam('f_untagged'),
  tagged: useQueryParam('f_tagged'),
  poe: useQueryParam('f_poe'), // "" | none | a PoE state
  neighbor: useQueryParam('f_neighbor'),
})
const activeColFilters = computed(() => Object.values(colFilter).filter((v) => v.trim()).length)
const showColFilters = ref(activeColFilters.value > 0)
function clearColFilters(): void {
  for (const key of Object.keys(colFilter) as (keyof typeof colFilter)[]) colFilter[key] = ''
}
const vlanName = (vid: number): string | undefined => props.vlans.find((v) => v.vid === vid)?.name
const portState = (p: Port): string => (!p.admin_up ? 'disabled' : p.oper_up ? 'up' : 'down')

const columnMatches = computed(() => {
  const name = textColumnMatcher(colFilter.name)
  const description = textColumnMatcher(colFilter.description)
  const neighbor = textColumnMatcher(colFilter.neighbor)
  const untagged = vlanColumnMatcher(colFilter.untagged, vlanName)
  const tagged = vlanColumnMatcher(colFilter.tagged, vlanName)
  return (p: Port): boolean =>
    name(p.name) &&
    (!colFilter.status || portState(p) === colFilter.status) &&
    description(p.description) &&
    untagged(p.untagged_vlans) &&
    tagged(p.tagged_vlans) &&
    (!colFilter.poe || (colFilter.poe === 'none' ? !p.poe : p.poe === colFilter.poe)) &&
    neighbor(p.neighbor)
})

const filtered = computed(() => {
  const q = search.value.trim().toLowerCase()
  const columns = columnMatches.value
  return props.ports.filter(
    (p) =>
      (!onlyUp.value || p.oper_up) &&
      (!onlyUplinks.value || p.is_uplink) &&
      columns(p) &&
      (!q ||
        [p.name, p.description, p.neighbor ?? '', ...p.untagged_vlans.map(String), ...p.tagged_vlans.map(String)].some((v) =>
          v.toLowerCase().includes(q),
        )),
  )
})

// Without a chosen column the ports stay in the order of the switch.
const { sort, sorted: rows } = useTableSort(() => filtered.value, {
  name: (p) => p.name,
  status: (p) => (!p.admin_up ? -1 : p.oper_up ? (p.speed_mbps ?? 0) + 1 : 0),
  description: (p) => p.description,
  untagged: (p) => p.untagged_vlans[0],
  tagged: (p) => p.tagged_vlans.length || null,
  poe: (p) => p.poe,
  neighbor: (p) => p.neighbor,
  macs: (p) => p.mac_count || null,
  lastChange: (p) => p.last_change_at,
}, null, true, 'sort')

// Port and status always stay; everything else can be hidden.
const OPTIONAL = ['description', 'untagged', 'tagged', 'poe', 'neighbor', 'macs', 'lastChange'] as const
const cols = useColumns<(typeof OPTIONAL)[number]>('ports')
const optionalColumns = computed(() => OPTIONAL.map((key) => ({ key, label: t(`ports.${key}`) })))
const shownOptional = computed(() => OPTIONAL.filter((key) => cols.shows(key)).length)

/** All columns of the ports currently shown, whatever is hidden on screen. */
function exportCsv(): void {
  downloadCsv(
    `ports-${props.deviceName ?? props.deviceId}`,
    [t('ports.port'), t('ports.status'), t('ports.speed'), t('ports.description'), t('ports.untagged'), t('ports.tagged'), t('ports.poe'), t('ports.neighbor'), t('ports.macs'), t('ports.lastChange')],
    rows.value.map((p) => [
      p.name,
      !p.admin_up ? t('ports.adminDown') : p.oper_up ? t('ports.up') : t('ports.down'),
      p.oper_up ? p.speed_mbps : null,
      p.description,
      p.untagged_vlans.join(', '),
      p.tagged_vlans.join(', '),
      p.poe ? t(`ports.poeStates.${p.poe}`) : '',
      p.neighbor,
      p.mac_count,
      csvDate(p.last_change_at),
    ]),
  )
}

async function toggle(port: Port): Promise<void> {
  if (expanded.value === port.id) {
    expanded.value = null
    return
  }
  expanded.value = port.id
  stats.value = null
  history.value = null
  ;[macs.value, stats.value, history.value] = await Promise.all([
    port.mac_count ? api.get<FdbEntry[]>(`/devices/${props.deviceId}/fdb`, { port_id: port.id }) : Promise.resolve([]),
    api.get<components['schemas']['PortStatsOut']>(`/devices/${props.deviceId}/ports/${port.id}/stats`).catch(() => null),
    api.get<components['schemas']['PortHistoryOut']>(`/devices/${props.deviceId}/ports/${port.id}/history`).catch(() => null),
  ])
}

/** "description: alt → neu, untagged: 10 → 20" */
function describeChange(old: unknown, now: unknown): string {
  const before = (old ?? {}) as Record<string, unknown>
  const after = (now ?? {}) as Record<string, unknown>
  const show = (v: unknown): string => (Array.isArray(v) ? v.join(', ') || '—' : v === null || v === '' ? '—' : String(v))
  return Object.keys(after)
    .map((key) => `${t(`history.fields.${key}`)}: ${show(before[key])} → ${show(after[key])}`)
    .join(' · ')
}

const EVENT_STYLE: Record<string, string> = {
  link_up: 'bg-green-500',
  link_down: 'bg-gray-400',
  speed: 'bg-amber-500',
  configured: 'bg-brand-500',
  changed: 'bg-orange-500',
}

function speed(mbps: number | null): string {
  if (!mbps) return ''
  return mbps >= 1000 ? `${mbps / 1000}G` : `${mbps}M`
}

function vlanList(vids: number[], max = 6): string {
  return vids.length > max ? `${vids.slice(0, max).join(', ')} +${vids.length - max}` : vids.join(', ')
}

const poeBadge = { delivering: 'badge-green', searching: 'badge-gray', disabled: 'badge-gray', fault: 'badge-red' } as const

/** the client list, searched for this MAC address */
function clientLink(mac: string): RouteLocationRaw {
  return { name: 'clients', query: { q: mac } }
}
</script>

<template>
  <div class="space-y-4">
    <div class="flex flex-wrap items-center gap-4">
      <div class="relative">
        <MagnifyingGlassIcon class="pointer-events-none absolute top-1/2 left-2.5 size-4 -translate-y-1/2 text-gray-400" />
        <input v-model="search" class="input w-64 pl-8" :placeholder="t('common.search')" />
      </div>
      <label class="flex items-center gap-2 text-sm"><input v-model="onlyUp" type="checkbox" class="rounded accent-brand-600" /> {{ t('ports.onlyUp') }}</label>
      <label class="flex items-center gap-2 text-sm"><input v-model="onlyUplinks" type="checkbox" class="rounded accent-brand-600" /> {{ t('ports.onlyUplinks') }}</label>
      <span class="ml-auto text-sm text-gray-500 dark:text-gray-400">{{ rows.length }} / {{ ports.length }}</span>
      <button
        type="button"
        class="btn btn-secondary btn-sm"
        :class="{ '!text-brand-600 dark:!text-brand-400': showColFilters || activeColFilters > 0 }"
        :aria-pressed="showColFilters"
        :title="t('ports.columnFilterHint')"
        @click="showColFilters = !showColFilters"
      >
        <FunnelIcon class="size-4" /> {{ t('ports.columnFilter') }}
        <span v-if="activeColFilters" class="badge badge-brand">{{ activeColFilters }}</span>
      </button>
      <button v-if="activeColFilters" type="button" class="link text-sm" @click="clearColFilters">{{ t('ports.clearFilters') }}</button>
      <UiColumnMenu :columns="optionalColumns" :state="cols" />
      <UiCsvButton :disabled="!rows.length" @click="exportCsv" />
    </div>

    <!-- Selection bar: stays visible while scrolling through long port lists -->
    <div
      v-if="canEdit && selected.size"
      class="sticky top-16 z-10 flex flex-wrap items-center gap-3 rounded-lg bg-brand-600 px-4 py-2.5 text-sm text-white shadow-lg"
    >
      <span class="font-medium">{{ t('change.selected', selected.size) }}</span>
      <span class="truncate font-mono text-xs text-brand-100">{{ selectedPorts.map((p) => p.name).join(', ') }}</span>
      <span class="hidden text-xs text-brand-200 lg:inline">{{ t('change.shiftHint') }}</span>
      <div class="ml-auto flex gap-2">
        <button type="button" class="btn btn-sm bg-white/10 text-white hover:bg-white/20" :disabled="switching" @click="setEnabled(true)">
          <PlayCircleIcon class="size-4" /> {{ t('change.enable') }}
        </button>
        <button type="button" class="btn btn-sm bg-white/10 text-white hover:bg-white/20" :disabled="switching" @click="setEnabled(false)">
          <PauseCircleIcon class="size-4" /> {{ t('change.disable') }}
        </button>
        <button type="button" class="btn btn-sm bg-white text-brand-700 hover:bg-brand-50" @click="edit(selectedPorts)">
          <PencilSquareIcon class="size-4" /> {{ t('change.editPorts', selected.size) }}
        </button>
        <button type="button" class="rounded-md p-1.5 text-brand-100 hover:bg-white/10" :title="t('change.clearSelection')" @click="selected = new Set()">
          <XMarkIcon class="size-4" />
        </button>
      </div>
    </div>

    <p v-if="!ports.length" class="card p-6 text-sm text-gray-500">{{ t('ports.noData') }}</p>

    <div v-else class="card table-wrap table-page">
      <table class="table">
        <thead>
          <tr>
            <th v-if="canEdit" class="w-6">
              <input type="checkbox" class="accent-brand-600" :title="t('change.selectAll')" :checked="selected.size > 0 && selected.size === rows.length" @change="toggleAll" />
            </th>
            <th class="w-6" />
            <UiSortTh :sort="sort" column="name">{{ t('ports.port') }}</UiSortTh>
            <UiSortTh :sort="sort" column="status">{{ t('ports.status') }}</UiSortTh>
            <UiSortTh v-if="cols.shows('description')" :sort="sort" column="description">{{ t('ports.description') }}</UiSortTh>
            <UiSortTh v-if="cols.shows('untagged')" :sort="sort" column="untagged">{{ t('ports.untagged') }}</UiSortTh>
            <UiSortTh v-if="cols.shows('tagged')" :sort="sort" column="tagged">{{ t('ports.tagged') }}</UiSortTh>
            <UiSortTh v-if="cols.shows('poe')" :sort="sort" column="poe">{{ t('ports.poe') }}</UiSortTh>
            <UiSortTh v-if="cols.shows('neighbor')" :sort="sort" column="neighbor">{{ t('ports.neighbor') }}</UiSortTh>
            <UiSortTh v-if="cols.shows('macs')" :sort="sort" column="macs" class="!text-right">{{ t('ports.macs') }}</UiSortTh>
            <UiSortTh v-if="cols.shows('lastChange')" :sort="sort" column="lastChange">{{ t('ports.lastChange') }}</UiSortTh>
            <th v-if="canEdit" class="w-8" />
          </tr>
          <tr v-if="showColFilters" class="col-filters">
            <th v-if="canEdit" />
            <th />
            <th><input v-model="colFilter.name" class="input input-xs" :placeholder="t('ports.filterText')" :aria-label="t('ports.port')" /></th>
            <th>
              <select v-model="colFilter.status" class="input input-xs" :aria-label="t('ports.status')">
                <option value="">{{ t('ports.filterAll') }}</option>
                <option value="up">{{ t('ports.up') }}</option>
                <option value="down">{{ t('ports.down') }}</option>
                <option value="disabled">{{ t('ports.adminDown') }}</option>
              </select>
            </th>
            <th v-if="cols.shows('description')">
              <input v-model="colFilter.description" class="input input-xs" :placeholder="t('ports.filterText')" :aria-label="t('ports.description')" />
            </th>
            <th v-if="cols.shows('untagged')">
              <input v-model="colFilter.untagged" class="input input-xs" :placeholder="t('ports.filterVlan')" :title="t('ports.filterVlanHint')" :aria-label="t('ports.untagged')" />
            </th>
            <th v-if="cols.shows('tagged')">
              <input v-model="colFilter.tagged" class="input input-xs" :placeholder="t('ports.filterVlan')" :title="t('ports.filterVlanHint')" :aria-label="t('ports.tagged')" />
            </th>
            <th v-if="cols.shows('poe')">
              <select v-model="colFilter.poe" class="input input-xs" :aria-label="t('ports.poe')">
                <option value="">{{ t('ports.filterAll') }}</option>
                <option v-for="state in ['delivering', 'searching', 'disabled', 'fault']" :key="state" :value="state">{{ t(`ports.poeStates.${state}`) }}</option>
                <option value="none">{{ t('ports.noPoe') }}</option>
              </select>
            </th>
            <th v-if="cols.shows('neighbor')">
              <input v-model="colFilter.neighbor" class="input input-xs" :placeholder="t('ports.filterText')" :aria-label="t('ports.neighbor')" />
            </th>
            <th v-if="cols.shows('macs')" />
            <th v-if="cols.shows('lastChange')" />
            <th v-if="canEdit" />
          </tr>
        </thead>
        <tbody>
          <template v-for="p in rows" :key="p.id">
            <tr
              :id="`port-${p.id}`"
              class="cursor-pointer scroll-mt-32"
              :class="{
                'bg-brand-50/50 dark:bg-brand-500/5': selected.has(p.id),
                'outline-2 -outline-offset-2 outline-amber-400 bg-amber-50 dark:bg-amber-400/10': highlighted === p.id,
              }"
              @click="toggle(p)"
            >
              <td v-if="canEdit" class="select-none" @click.stop="toggleSelect(p.id, $event)">
                <input type="checkbox" class="pointer-events-none accent-brand-600" :checked="selected.has(p.id)" tabindex="-1" />
              </td>
              <td class="text-gray-400">
                <ChevronDownIcon v-if="expanded === p.id" class="size-4" />
                <ChevronRightIcon v-else class="size-4" />
              </td>
              <td class="font-medium whitespace-nowrap text-gray-900 dark:text-white">
                {{ p.name }}
                <span v-if="p.kind === 'lag'" class="badge badge-brand ml-1 font-sans">{{ t('ports.lag') }}</span>
                <span v-else-if="p.is_uplink" class="badge badge-blue ml-1 font-sans">{{ t('ports.uplink') }}</span>
                <LinkIcon v-if="p.port_profile_id != null" class="ml-1 inline size-3.5 text-brand-600 dark:text-brand-400" :title="t('ports.bound')" />
              </td>
              <td class="whitespace-nowrap">
                <span v-if="!p.admin_up" class="badge badge-gray">{{ t('ports.adminDown') }}</span>
                <span v-else-if="p.oper_up" class="badge badge-green">{{ t('ports.up') }} {{ speed(p.speed_mbps) }}</span>
                <span v-else class="badge badge-gray">{{ t('ports.down') }}</span>
              </td>
              <td v-if="cols.shows('description')" class="max-w-56 truncate" :title="p.description">{{ p.description }}</td>
              <td v-if="cols.shows('untagged')" class="whitespace-nowrap">
                {{ p.untagged_vlans.join(', ') }}
              </td>
              <td v-if="cols.shows('tagged')" class="text-gray-500" :title="p.tagged_vlans.join(', ')">{{ vlanList(p.tagged_vlans) }}</td>
              <td v-if="cols.shows('poe')">
                <span v-if="p.poe" class="badge" :class="poeBadge[p.poe]">
                  <BoltIcon v-if="p.poe === 'delivering'" class="size-3" />{{ t(`ports.poeStates.${p.poe}`) }}
                </span>
              </td>
              <td v-if="cols.shows('neighbor')" class="max-w-48 truncate" @click.stop>
                <RouterLink v-if="p.neighbor_device_id" :to="{ name: 'device', params: { id: p.neighbor_device_id } }" class="link">{{ p.neighbor }}</RouterLink>
                <span v-else :title="p.neighbor ?? ''">{{ p.neighbor }}</span>
              </td>
              <td v-if="cols.shows('macs')" class="text-right tabular-nums">{{ p.mac_count || '' }}</td>
              <td v-if="cols.shows('lastChange')" class="text-xs whitespace-nowrap text-gray-500 tabular-nums dark:text-gray-400">
                <UiTime :value="p.last_change_at" empty="" />
              </td>
              <td v-if="canEdit" @click.stop>
                <button type="button" class="btn-icon" :title="t('change.edit')" @click="edit([p])"><PencilSquareIcon class="size-4" /></button>
              </td>
            </tr>
            <tr v-if="expanded === p.id" class="bg-gray-50 hover:bg-gray-50 dark:bg-white/[0.02] dark:hover:bg-white/[0.02]">
              <td :colspan="canEdit ? 2 : 1" />
              <td :colspan="shownOptional + (canEdit ? 3 : 2)" class="py-3">
                <div class="grid gap-x-8 gap-y-1 text-xs sm:grid-cols-2 lg:grid-cols-4">
                  <div><span class="text-gray-500">ifIndex:</span> {{ p.if_index }}</div>
                  <div><span class="text-gray-500">PVID:</span> {{ p.pvid ?? '—' }}</div>
                  <div><span class="text-gray-500">MAC:</span> <span class="font-mono">{{ p.mac_address ?? '—' }}</span></div>
                  <div><span class="text-gray-500">{{ t('ports.tagged') }}:</span> {{ p.tagged_vlans.join(', ') || '—' }}</div>
                </div>
                <TrafficChart v-if="stats" class="mt-3" :points="stats.points" :speed-mbps="stats.speed_mbps" />
                <table v-if="macs.length" class="mt-3 text-xs">
                  <tr v-for="m in macs" :key="`${m.vid}-${m.mac_address}`">
                    <td class="py-0.5 pr-6 font-mono">
                      <RouterLink :to="clientLink(m.mac_address)" class="link" :title="t('ports.showClient')">{{ m.mac_address }}</RouterLink>
                    </td>
                    <td class="py-0.5 pr-6">VLAN {{ m.vid ?? '?' }}</td>
                    <td class="py-0.5">{{ m.ip_addresses.join(', ') }}</td>
                  </tr>
                </table>
                <div v-if="history" class="mt-4 grid gap-6 lg:grid-cols-2">
                  <div>
                    <p class="mb-2 text-xs font-medium text-gray-500">{{ t('history.events') }}</p>
                    <ol v-if="history.events.length" class="max-h-64 space-y-1.5 overflow-y-auto pr-2 text-xs">
                      <li v-for="(e, i) in history.events" :key="i" class="flex gap-2">
                        <span class="mt-1 size-2 shrink-0 rounded-full" :class="EVENT_STYLE[e.kind] ?? 'bg-gray-400'" />
                        <span class="w-28 shrink-0 text-gray-500 tabular-nums">{{ formatDateTime(e.at, locale) }}</span>
                        <span class="min-w-0">
                          <span class="font-medium">{{ t(`history.kinds.${e.kind}`) }}</span>
                          <template v-if="e.kind === 'speed'"> {{ speed(e.old as number) || '—' }} → {{ speed(e.new as number) }}</template>
                          <template v-else-if="e.new"> – {{ describeChange(e.old, e.new) }}</template>
                          <span v-if="e.actor" class="text-gray-500"> ({{ e.actor }})</span>
                        </span>
                      </li>
                    </ol>
                    <p v-else class="text-xs text-gray-500">{{ t('history.noEvents') }}</p>
                  </div>
                  <div>
                    <p class="mb-2 text-xs font-medium text-gray-500">{{ t('history.devices') }}</p>
                    <table v-if="history.devices.length" class="w-full text-xs">
                      <tr v-for="d in history.devices" :key="d.mac_address" class="align-top">
                        <td class="py-0.5 pr-3 font-mono">
                          <RouterLink :to="clientLink(d.mac_address)" class="link" :title="t('ports.showClient')">{{ d.mac_address }}</RouterLink>
                        </td>
                        <td class="py-0.5 pr-3">
                          {{ d.hostname || d.ip_address || '' }}
                          <span v-if="d.vendor" class="block text-gray-500" :title="d.vendor">{{ shortVendor(d.vendor) }}</span>
                        </td>
                        <td class="py-0.5 text-right whitespace-nowrap text-gray-500 tabular-nums">
                          {{ formatDateTime(d.first_seen_at, locale) }} – {{ formatDateTime(d.last_seen_at, locale) }}
                        </td>
                      </tr>
                    </table>
                    <p v-else class="text-xs text-gray-500">{{ t('history.noDevices') }}</p>
                  </div>
                </div>
              </td>
            </tr>
          </template>
        </tbody>
      </table>
    </div>

    <PortEditDialog v-model:open="editOpen" :device-id="deviceId" :site-id="siteId" :ports="editPorts" :all-ports="ports" :vlans="vlans" @applied="onApplied" />
  </div>
</template>
