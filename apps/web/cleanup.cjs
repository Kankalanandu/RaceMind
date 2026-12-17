const fs = require('fs');

function clean(filePath) {
  let c = fs.readFileSync(filePath, 'utf8');
  c = c.replace(/import React from 'react';\r?\n?/g, '');
  c = c.replace(/import React, \{/g, 'import {');
  
  if (filePath.endsWith('MetricCard.tsx')) {
     c = c.replace(/import \{ cn \} from '\.\.\/\.\.\/lib\/utils';\r?\n?/g, '');
  }

  if (filePath.endsWith('Admin.tsx')) {
    c = c.replace(/ShieldCheck,\r?\n/g, '');
    c = c.replace(/\s+Wrench,\r?\n/g, '\n');
    c = c.replace(/type="DERIVED METRIC"/g, 'type="derived"');
  }

  if (filePath.endsWith('AIInsights.tsx')) {
    c = c.replace(/Cpu,\s*/g, '');
    c = c.replace(/type="PREDICTION"/g, 'type="prediction"');
  }

  if (filePath.endsWith('Circuits.tsx')) {
    c = c.replace(/Compass,\s*/g, '');
    c = c.replace(/ShieldCheck,\s*/g, '');
    c = c.replace(/type="OBSERVED FACT"/g, 'type="observed"');
  }

  if (filePath.endsWith('ConstructorIntelligence.tsx')) {
    c = c.replace(/type="DERIVED METRIC"/g, 'type="derived"');
  }

  if (filePath.endsWith('Dashboard.tsx')) {
    c = c.replace(/Activity,\s*/g, '');
    c = c.replace(/, SectionHeader/g, '');
  }

  if (filePath.endsWith('Drivers.tsx')) {
    c = c.replace(/type="DERIVED METRIC"/g, 'type="derived"');
  }

  if (filePath.endsWith('LiveRaceIntelligence.tsx')) {
    c = c.replace(/Zap,\s*/g, '');
    c = c.replace(/, SectionHeader/g, '');
    c = c.replace(/import \{\s*\} from '\.\.\/components\/ui\/Card';\r?\n?/g, '');
  }

  if (filePath.endsWith('Predictions.tsx')) {
    c = c.replace(/type="PREDICTION"/g, 'type="prediction"');
  }

  if (filePath.endsWith('RaceExplorer.tsx')) {
    c = c.replace(/ShieldCheck,\s*/g, '');
    c = c.replace(/import \{ Badge \} from '\.\.\/components\/ui\/Badge';\r?\n?/g, '');
    c = c.replace(/type="OBSERVED FACT"/g, 'type="observed"');
  }

  if (filePath.endsWith('Research.tsx')) {
    c = c.replace(/Database,\s*/g, '');
    c = c.replace(/type="DERIVED METRIC"/g, 'type="derived"');
  }

  if (filePath.endsWith('Simulation.tsx')) {
    c = c.replace(/Sliders,\s*/g, '');
    c = c.replace(/type="SIMULATION"/g, 'type="simulation"');
  }

  if (filePath.endsWith('Strategy.tsx')) {
    c = c.replace(/type="OBSERVED FACT"/g, 'type="observed"');
  }

  if (filePath.endsWith('Telemetry.tsx')) {
    c = c.replace(/Activity,\s*/g, '');
    c = c.replace(/type="OBSERVED FACT"/g, 'type="observed"');
  }

  fs.writeFileSync(filePath, c);
}

const files = [
  'src/components/ui/ErrorState.tsx',
  'src/components/ui/LoadingState.tsx',
  'src/components/ui/MetricCard.tsx',
  'src/pages/Admin.tsx',
  'src/pages/AIInsights.tsx',
  'src/pages/Circuits.tsx',
  'src/pages/ConstructorIntelligence.tsx',
  'src/pages/Dashboard.tsx',
  'src/pages/Drivers.tsx',
  'src/pages/LiveRaceIntelligence.tsx',
  'src/pages/Predictions.tsx',
  'src/pages/RaceExplorer.tsx',
  'src/pages/Research.tsx',
  'src/pages/Simulation.tsx',
  'src/pages/Strategy.tsx',
  'src/pages/Telemetry.tsx'
];

files.forEach(f => {
  try { clean(f); console.log('Cleaned ' + f); } 
  catch(e) { console.error('Error in ' + f + ':', e.message); }
});
