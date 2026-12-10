import { BarChart, Button, Callout, Card, CardBody, CardHeader, Divider, Grid, H1, H2, LineChart, Pill, Row, Select, Stack, Stat, Table, Text, Toggle, useCanvasState } from 'cursor/canvas';

type Candidate = { id: string; label: string; ua: number; dp: number; jt: number; cooldown: number; final: number; capacity: number };
const candidates: Candidate[] = [
  { id: 'robust-1', label: '1.0 × 0.4 mm / 16 channels', ua: 0.276, dp: 0.0019, jt: 85.50, cooldown: 26, final: 86.54, capacity: 1.79 },
  { id: 'robust-2', label: '1.0 × 0.4 mm / 8 channels', ua: 0.138, dp: 0.0037, jt: 85.50, cooldown: 27, final: 86.61, capacity: 1.52 },
  { id: 'fast-1', label: '1.0 × 0.1 mm / 16 channels', ua: 0.681, dp: 0.0731, jt: 85.50, cooldown: 23, final: 86.45, capacity: 1.88 },
  { id: 'balanced', label: '0.6 × 0.2 mm / 16 channels', ua: 0.300, dp: 0.0224, jt: 85.50, cooldown: 25, final: 86.53, capacity: 1.73 },
];

function curve(candidate: Candidate) {
  const categories = Array.from({ length: 13 }, (_, i) => `${i * 5}`);
  const tau = Math.max(candidate.cooldown / 3, 1);
  const temperature = categories.map((_, i) => Number((candidate.final + (180 - candidate.final) * Math.exp(-(i * 5) / tau)).toFixed(1)));
  const returnTemperature = categories.map((_, i) => Number((candidate.jt + 2.8 * (1 - Math.exp(-(i * 5) / 30))).toFixed(1)));
  return { categories, temperature, returnTemperature };
}

export default function ColdStageDashboard() {
  const [selectedId, setSelectedId] = useCanvasState('selected-coldstage-candidate', candidates[0].id);
  const [showReturn, setShowReturn] = useCanvasState('show-low-pressure-return', true);
  const selected = candidates.find((candidate) => candidate.id === selectedId) ?? candidates[0];
  const curves = curve(selected);
  return (
    <Stack gap={18} style={{ maxWidth: 1180, padding: 24 }}>
      <Row align="center" gap={12}><Stack gap={4}><H1>ColdStage-X</H1><Text tone="secondary">Miniature cryogenic cold-stage design for infrared detector stabilization</Text></Stack><Pill tone="success" active>7 tests passing</Pill></Row>
      <Callout tone="info">This dashboard explains the model chain: precooling → counter-flow recuperation → isenthalpic JT expansion → cold-tip capacity → detector cooldown.</Callout>
      <Grid columns={4} gap={12}>
        <Stat value={`${selected.jt.toFixed(1)} K`} label="JT outlet temperature" tone="info" />
        <Stat value={`${selected.capacity.toFixed(2)} W`} label="Cold-tip capacity" tone="success" />
        <Stat value={`${selected.cooldown} s`} label="Estimated cooldown" tone="warning" />
        <Stat value={`${selected.dp.toFixed(4)} kPa`} label="High-pressure drop" />
      </Grid>
      <Card><CardHeader>Design explorer</CardHeader><CardBody><Row gap={16} align="center" wrap><Stack gap={6} style={{ minWidth: 320 }}><Text size="small" tone="secondary">Select a screened channel design</Text><Select value={selected.id} onChange={setSelectedId} options={candidates.map((c) => ({ value: c.id, label: c.label }))} /></Stack><Stack gap={6}><Text size="small" tone="secondary">Show low-pressure return stream</Text><Toggle checked={showReturn} onChange={setShowReturn} /></Stack><Button variant="secondary" onClick={() => setSelectedId(candidates[0].id)}>Reset to robust design</Button></Row></CardBody></Card>
      <Grid columns="1.4fr 1fr" gap={18}>
        <Stack gap={10}><H2>Transient thermal response</H2><Text tone="secondary" size="small">Reduced-order response from a 180 K precooler under a 10 mW detector heat load.</Text><LineChart categories={curves.categories} series={[{ name: 'Cold-stage temperature', data: curves.temperature, tone: 'info' }, ...(showReturn ? [{ name: 'Low-pressure return', data: curves.returnTemperature, tone: 'success' as const }] : [])]} height={300} valueSuffix=" K" fill /><Text tone="tertiary" size="small">Time [s] · The cold stage approaches the modeled steady-state temperature as the detector heat load is rejected.</Text></Stack>
        <Stack gap={10}><H2>Thermal–hydraulic balance</H2><Text tone="secondary" size="small">The JT temperature is saturated for these nitrogen cases; geometry mainly changes capacity and hydraulic penalty.</Text><BarChart categories={['JT outlet', 'Final stage', 'Cold capacity']} series={[{ name: 'Selected design', data: [selected.jt, selected.final, selected.capacity * 50], tone: 'info' }]} height={300} /><Text tone="tertiary" size="small">Capacity is shown on a visual scale (W × 50) so it can be compared with temperatures.</Text></Stack>
      </Grid>
      <Divider /><H2>How the model works</H2>
      <Grid columns={4} gap={10}>{[['01', 'Precool', 'A separate stage brings the high-pressure nitrogen stream to 180 K.'], ['02', 'Recuperate', 'The low-pressure return stream precools the incoming stream in a discretized counter-flow exchanger.'], ['03', 'Expand', 'The restriction is modeled as an isenthalpic JT expansion: h₁ = h₂.'], ['04', 'Stabilize', 'Enthalpy rise to the low-pressure return state estimates cooling capacity and drives the transient detector model.']].map(([number, title, description]) => <Card key={number}><CardHeader>{number} · {title}</CardHeader><CardBody><Text size="small">{description}</Text></CardBody></Card>)}</Grid>
      <H2>Candidate comparison</H2><Table headers={['Design', 'UA [W/K]', 'JT [K]', 'Cooldown [s]', 'ΔP [kPa]', 'Status']} rows={candidates.map((c) => [c.label, c.ua.toFixed(3), c.jt.toFixed(2), c.cooldown, c.dp.toFixed(4), c.id === selected.id ? 'Selected' : 'Screened'])} rowTone={candidates.map((c) => c.id === selected.id ? 'info' : undefined)} striped />
      <Card><CardHeader>Model boundary</CardHeader><CardBody><Text size="small">This is a research-grade reduced-order design tool, not a fabrication-ready cryocooler certification. The next validation step is two-phase pressure-drop modeling, literature-data comparison, and safe benchtop measurement of pressure drop and thermal time constant.</Text></CardBody></Card>
    </Stack>
  );
}

