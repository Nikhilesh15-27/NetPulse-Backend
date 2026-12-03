import { useEffect, useRef, useState, type FormEvent } from 'react'
import { ArrowUpRight, Boxes, CheckCircle2, ChevronDown, CircleHelp, ClipboardList, ExternalLink, Layers3, LoaderCircle, Network, Plus, RefreshCw, Search, Server, Wifi, WifiOff, X } from 'lucide-react'
import './App.css'
import './DeviceFilters.css'

type Device = {
  device_id: string
  name: string
  device_type: 'router' | 'switch' | 'server'
  ip_address: string
  status: 'online' | 'offline'
}
type DeviceStatus = Device['status']
type DeviceType = Device['device_type']

type DeviceState =
  | { kind: 'loading' }
  | { kind: 'error' }
  | { kind: 'success'; devices: Device[] }

type DeviceForm = {
  name: string
  device_type: Device['device_type'] | ''
  ip_address: string
}

type DeviceFormErrors = Partial<Record<keyof DeviceForm, string>>

const DEVICES_ENDPOINT = '/api/devices'
const DEVICE_TYPES: Device['device_type'][] = ['router', 'switch', 'server']
const DEVICE_STATUSES: DeviceStatus[] = ['online', 'offline']
const EMPTY_DEVICE_FORM: DeviceForm = {
  name: '',
  device_type: '',
  ip_address: '',
}

async function getDevices(params: URLSearchParams, signal: AbortSignal): Promise<Device[]> {
  const query = params.toString()
  const url = query ? `${DEVICES_ENDPOINT}?${query}` : DEVICES_ENDPOINT
  const response = await fetch(url, { signal })
  if (!response.ok) throw new Error('Could not load devices')
  return response.json()
}

function isIpv4Address(value: string): boolean {
  const octets = value.split('.')
  return octets.length === 4 && octets.every((octet) => /^(25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)$/.test(octet))
}

function validateDeviceForm(form: DeviceForm): DeviceFormErrors {
  const errors: DeviceFormErrors = {}
  const name = form.name.trim()

  if (!name) errors.name = 'Enter a device name.'
  else if (name.length > 100) errors.name = 'Device names must be 100 characters or fewer.'

  if (!form.device_type) errors.device_type = 'Choose a device type.'
  if (!isIpv4Address(form.ip_address.trim())) errors.ip_address = 'Enter a valid IPv4 address.'

  return errors
}

function getRegistrationError(payload: unknown, statusCode: number): string {
  if (statusCode === 409) return 'A device with this ID already exists. Please try again.'

  if (typeof payload === 'object' && payload !== null && 'detail' in payload) {
    const detail = payload.detail
    if (typeof detail === 'string') return detail
    if (Array.isArray(detail)) {
      const messages = detail.flatMap((entry: unknown) => {
        if (typeof entry === 'object' && entry !== null && 'msg' in entry && typeof entry.msg === 'string') {
          return [entry.msg]
        }
        return []
      })
      if (messages.length > 0) return messages.join(' ')
    }
  }

  return statusCode === 422
    ? 'Please check the device details and try again.'
    : 'Could not register the device. Please try again.'
}

function App() {
  const [state, setState] = useState<DeviceState>({ kind: 'loading' })
  const [summaryState, setSummaryState] = useState<DeviceState>({ kind: 'loading' })
  const [requestNumber, setRequestNumber] = useState(0)
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState<DeviceStatus | ''>('')
  const [deviceTypeFilter, setDeviceTypeFilter] = useState<DeviceType | ''>('')
  const [isRegistrationOpen, setIsRegistrationOpen] = useState(false)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [form, setForm] = useState<DeviceForm>(EMPTY_DEVICE_FORM)
  const [formErrors, setFormErrors] = useState<DeviceFormErrors>({})
  const [submissionError, setSubmissionError] = useState<string | null>(null)
  const [successMessage, setSuccessMessage] = useState<string | null>(null)
  const dialogRef = useRef<HTMLDialogElement>(null)

  useEffect(() => {
    const controller = new AbortController()

    async function loadFilteredDevices() {
      setState({ kind: 'loading' })
      try {
        const params = new URLSearchParams()
        if (search.trim()) params.set('search', search.trim())
        if (statusFilter) params.set('status', statusFilter)
        if (deviceTypeFilter) params.set('device_type', deviceTypeFilter)
        const devices = await getDevices(params, controller.signal)
        if (!controller.signal.aborted) setState({ kind: 'success', devices })
      } catch {
        if (!controller.signal.aborted) setState({ kind: 'error' })
      }
    }

    void loadFilteredDevices()
    return () => controller.abort()
  }, [deviceTypeFilter, requestNumber, search, statusFilter])

  useEffect(() => {
    const controller = new AbortController()

    async function loadSummaryDevices() {
      try {
        const devices = await getDevices(new URLSearchParams(), controller.signal)
        if (!controller.signal.aborted) setSummaryState({ kind: 'success', devices })
      } catch {
        if (!controller.signal.aborted) setSummaryState({ kind: 'error' })
      }
    }

    void loadSummaryDevices()
    return () => controller.abort()
  }, [requestNumber])

  useEffect(() => {
    const dialog = dialogRef.current
    if (isRegistrationOpen && dialog && !dialog.open) dialog.showModal()
  }, [isRegistrationOpen])

  function refreshDevices() {
    setState({ kind: 'loading' })
    setSummaryState({ kind: 'loading' })
    setRequestNumber((current) => current + 1)
  }

  function clearFilters() {
    setSearch('')
    setStatusFilter('')
    setDeviceTypeFilter('')
  }

  function openRegistrationForm() {
    setForm(EMPTY_DEVICE_FORM)
    setFormErrors({})
    setSubmissionError(null)
    setSuccessMessage(null)
    setIsRegistrationOpen(true)
  }

  function closeRegistrationForm() {
    if (isSubmitting) return
    setIsRegistrationOpen(false)
  }

  async function submitRegistration(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSubmissionError(null)

    const validationErrors = validateDeviceForm(form)
    setFormErrors(validationErrors)
    if (Object.keys(validationErrors).length > 0 || !form.device_type) return

    setIsSubmitting(true)
    try {
      const response = await fetch(DEVICES_ENDPOINT, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: form.name.trim(),
          device_type: form.device_type,
          ip_address: form.ip_address.trim(),
        }),
      })

      if (!response.ok) {
        const errorPayload: unknown = await response.json().catch(() => null)
        setSubmissionError(getRegistrationError(errorPayload, response.status))
        return
      }

      const createdDevice: Device = await response.json()
      setSuccessMessage(`${createdDevice.name} was added to the inventory.`)
      setForm(EMPTY_DEVICE_FORM)
      setFormErrors({})
      setIsRegistrationOpen(false)
      refreshDevices()
    } catch {
      setSubmissionError('Unable to reach NetPulse. Check the API connection and try again.')
    } finally {
      setIsSubmitting(false)
    }
  }

  const devices = state.kind === 'success' ? state.devices : []
  const summaryDevices = summaryState.kind === 'success' ? summaryState.devices : []
  const onlineCount = summaryDevices.filter((device) => device.status === 'online').length
  const offlineCount = summaryDevices.filter((device) => device.status === 'offline').length
  const formatCount = (count: number) => new Intl.NumberFormat('en-US').format(count)
  const summaryCount = summaryState.kind === 'success' ? formatCount(summaryDevices.length) : '—'
  const inventoryCount = state.kind === 'success' ? formatCount(devices.length) : '—'
  const hasActiveFilters = Boolean(search.trim() || statusFilter || deviceTypeFilter)

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <a className="brand" href="#devices" aria-label="NetPulse home"><span className="brand-mark"><Layers3 size={21} strokeWidth={2.2} /></span><span>netpulse<span className="brand-period">.</span></span></a>
        <div className="workspace-label">WORKSPACE</div>
        <div className="workspace-switch"><span className="workspace-icon">N</span><span className="workspace-name"><strong>My workspace</strong><small>Network monitoring</small></span><ChevronDown size={15} /></div>
        <div className="nav-label">MANAGE</div>
        <nav className="nav" aria-label="Main navigation"><a className="nav-active" href="#devices"><Boxes size={18} /> Devices <span>{summaryCount}</span></a></nav>
        <div className="sidebar-bottom"><a className="help-link" href="http://127.0.0.1:8000/docs" target="_blank" rel="noreferrer"><CircleHelp size={18} /> API documentation <ExternalLink size={14} /></a><div className="sidebar-profile"><span className="profile-avatar">N</span><span><strong>NetPulse</strong><small>Your workspace</small></span></div></div>
      </aside>
      <main className="main" id="devices">
        <header className="topbar"><div className="breadcrumbs">Workspace <span>/</span> <strong>Devices</strong></div><div className="topbar-right"><span className="live-dot" /> Network workspace <span className="top-avatar">N</span></div></header>
        <div className="content">
          <div className="page-heading"><div><div className="eyebrow"><span /> NETWORK MONITORING</div><h1>Devices</h1><p>Your network, all in one place.</p></div><button className="primary-button add-device-button" onClick={openRegistrationForm}><Plus size={16} /> Add Device</button></div>
          {successMessage && <div className="form-feedback" role="status"><CheckCircle2 size={18} /><span>{successMessage}</span><button className="icon-button" type="button" aria-label="Dismiss success message" onClick={() => setSuccessMessage(null)}><X size={16} /></button></div>}
          <section className="overview device-overview" aria-label="Device overview">
            <div className="overview-intro"><span className="section-kicker">AT A GLANCE</span><h2>Your network,<br />in numbers<span>.</span></h2><p>An overview of your devices.</p><div className="intro-decoration"><span /><span /><span /><span /></div></div>
            <div className="metric"><div className="metric-top"><span className="metric-icon coral"><Network size={19} /></span><ArrowUpRight size={16} /></div><div className="metric-value">{summaryCount}</div><div className="metric-name">Total Devices</div><div className="metric-note">Devices in inventory</div></div>
            <div className="metric"><div className="metric-top"><span className="metric-icon mint"><Wifi size={19} /></span><ArrowUpRight size={16} /></div><div className="metric-value">{summaryState.kind === 'success' ? formatCount(onlineCount) : '—'}</div><div className="metric-name">Online Devices</div><div className="metric-note">Currently online</div></div>
            <div className="metric"><div className="metric-top"><span className="metric-icon yellow"><WifiOff size={19} /></span><ArrowUpRight size={16} /></div><div className="metric-value">{summaryState.kind === 'success' ? formatCount(offlineCount) : '—'}</div><div className="metric-name">Offline Devices</div><div className="metric-note">Currently offline</div></div>
          </section>
          <section className="inventory-section" aria-labelledby="inventory-heading">
            <div className="section-heading"><div><div className="section-kicker">THE FULL PICTURE</div><h2 id="inventory-heading">Device inventory <span>{inventoryCount}</span></h2><p>A closer look at your network devices.</p></div><button className="icon-button refresh-button" onClick={refreshDevices} aria-label="Refresh devices" title="Refresh devices" disabled={state.kind === 'loading'}><RefreshCw size={17} className={state.kind === 'loading' ? 'spin' : ''} /></button></div>
            <div className="device-filters" aria-label="Search and filter devices">
              <label className="search-wrap" htmlFor="device-search"><Search size={16} aria-hidden="true" /><input id="device-search" type="search" value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search name or IP address" aria-label="Search devices by name or IP address" /></label>
              <label className="filter-select"><span>Status</span><select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value as DeviceStatus | '')} aria-label="Filter by status"><option value="">All</option>{DEVICE_STATUSES.map((status) => <option key={status} value={status}>{status[0].toUpperCase() + status.slice(1)}</option>)}</select></label>
              <label className="filter-select"><span>Device type</span><select value={deviceTypeFilter} onChange={(event) => setDeviceTypeFilter(event.target.value as DeviceType | '')} aria-label="Filter by device type"><option value="">All</option>{DEVICE_TYPES.map((deviceType) => <option key={deviceType} value={deviceType}>{deviceType[0].toUpperCase() + deviceType.slice(1)}</option>)}</select></label>
              <button className="clear-filters-button" type="button" onClick={clearFilters} disabled={!hasActiveFilters}><X size={15} /> Clear Filters</button>
            </div>
            {state.kind === 'loading' ? <div className="empty-state" role="status"><LoaderCircle className="spin" size={26} /><p>Loading devices...</p></div> : state.kind === 'error' ? <div className="empty-state error-state" role="alert"><CircleHelp size={26} /><h3>Couldn't load your devices</h3><p>Unable to connect to the device API. Check that the server is running and try again.</p><button className="secondary-button" onClick={refreshDevices}>Try again</button></div> : devices.length === 0 ? <div className="empty-state" role="status"><ClipboardList size={27} /><h3>No devices found</h3><p>There are no devices in your inventory.</p></div> : <div className="table-scroll"><table><thead><tr><th scope="col">ID</th><th scope="col">NAME</th><th scope="col">TYPE</th><th scope="col">IP ADDRESS</th><th scope="col">STATUS</th></tr></thead><tbody>{devices.map((device, index) => <tr key={device.device_id}><td className="muted-cell">{device.device_id}</td><td><div className="product-cell"><span className={`product-icon color-${index % 4}`}><Server size={20} /></span><span className="product-copy"><strong>{device.name}</strong></span></div></td><td className="device-type">{device.device_type}</td><td className="muted-cell">{device.ip_address}</td><td><span className={`status ${device.status === 'online' ? 'status-in' : 'status-out'}`}><span />{device.status === 'online' ? 'Online' : 'Offline'}</span></td></tr>)}</tbody></table></div>}
            {state.kind === 'success' && devices.length === 0 && hasActiveFilters && <div className="empty-filter-actions"><p>No devices match your search and filters.</p><button className="secondary-button" type="button" onClick={clearFilters}>Clear Filters</button></div>}
            {state.kind === 'success' && <div className="table-footer"><span>Showing <strong>{formatCount(devices.length)}</strong> devices</span><span>NetPulse <span className="footer-star">✳</span></span></div>}
          </section>
          <footer className="page-footer"><span>NETPULSE / DEVICES</span><span>Network overview.</span></footer>
        </div>
        {isRegistrationOpen && <dialog ref={dialogRef} className="registration-dialog" aria-labelledby="registration-title" onClose={() => setIsRegistrationOpen(false)}>
          <section className="modal">
            <div className="modal-heading">
              <div className="modal-title-group"><span className="modal-icon"><Server size={20} /></span><div><div className="section-kicker">DEVICE REGISTRATION</div><h2 id="registration-title">Add <span>device</span></h2></div></div>
              <button className="icon-button" type="button" aria-label="Close registration form" onClick={closeRegistrationForm} disabled={isSubmitting}><X size={18} /></button>
            </div>
            <p className="modal-description">Add a network device to your inventory. New devices start online.</p>
            <form onSubmit={submitRegistration} noValidate aria-busy={isSubmitting}>
              <label htmlFor="device-name">Device name <span aria-hidden="true">*</span>
                <input id="device-name" name="name" value={form.name} onChange={(event) => setForm((current) => ({ ...current, name: event.target.value }))} placeholder="e.g. edge-router-01" maxLength={100} autoComplete="off" required autoFocus aria-invalid={Boolean(formErrors.name)} aria-describedby={formErrors.name ? 'device-name-error' : undefined} />
                {formErrors.name && <small className="field-error" id="device-name-error">{formErrors.name}</small>}
              </label>
              <div className="form-row">
                <label htmlFor="device-type">Device type <span aria-hidden="true">*</span>
                  <select id="device-type" name="device_type" value={form.device_type} onChange={(event) => setForm((current) => ({ ...current, device_type: event.target.value as DeviceForm['device_type'] }))} required aria-invalid={Boolean(formErrors.device_type)} aria-describedby={formErrors.device_type ? 'device-type-error' : undefined}>
                    <option value="">Select type</option>
                    {DEVICE_TYPES.map((deviceType) => <option key={deviceType} value={deviceType}>{deviceType[0].toUpperCase() + deviceType.slice(1)}</option>)}
                  </select>
                  {formErrors.device_type && <small className="field-error" id="device-type-error">{formErrors.device_type}</small>}
                </label>
                <label htmlFor="device-ip">IPv4 address <span aria-hidden="true">*</span>
                  <input id="device-ip" name="ip_address" value={form.ip_address} onChange={(event) => setForm((current) => ({ ...current, ip_address: event.target.value }))} placeholder="192.0.2.10" inputMode="decimal" maxLength={15} autoComplete="off" required aria-invalid={Boolean(formErrors.ip_address)} aria-describedby={formErrors.ip_address ? 'device-ip-error' : undefined} />
                  {formErrors.ip_address && <small className="field-error" id="device-ip-error">{formErrors.ip_address}</small>}
                </label>
              </div>
              {submissionError && <div className="form-error" role="alert">{submissionError}</div>}
              <div className="modal-actions">
                <button className="secondary-button" type="button" onClick={closeRegistrationForm} disabled={isSubmitting}>Cancel</button>
                <button className="primary-button" type="submit" disabled={isSubmitting}>{isSubmitting ? <LoaderCircle className="spin" size={16} /> : <Plus size={16} />}{isSubmitting ? 'Registering…' : 'Register device'}</button>
              </div>
            </form>
          </section>
        </dialog>}
      </main>
    </div>
  )
}

export default App