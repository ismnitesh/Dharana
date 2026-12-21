const decisions = [
  { event: 'Selected MongoDB for project data.', database: 'MongoDB' },
  { event: 'Migrated project data to PostgreSQL.', database: 'PostgreSQL' },
  { event: 'Added Redis for background jobs.' },
];

export function historyAt(month) {
  const records = decisions.slice(0, month + 1);
  return {
    database: records.findLast(record => record.database).database,
    events: records.map(record => record.event),
  };
}
