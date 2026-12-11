"""Minimal as-of selector for records with independently sourced availability.

A published timestamp is caller-supplied evidence, not inferred from the report
period or SEC acceptance. This selector does not create a PIT price history.
"""
from datetime import datetime,timezone

def timestamp(value):
 if not isinstance(value,str) or not value:raise ValueError('availability and decision timestamps must be nonempty strings')
 dt=datetime.fromisoformat(value.replace('Z','+00:00'))
 if dt.tzinfo is None or dt.utcoffset() is None:raise ValueError('timestamp must include a UTC offset')
 return dt.astimezone(timezone.utc)

def select_asof(records, decision_at):
 """Latest already-available vintage for each (entity,field,period_end).

Every record needs a source identifier and an independently established
availability timestamp. Unknown timestamps fail closed, even on future rows.
The output may include announced future effective events; callers must separately
apply their feature's effective-date rule. Input publication claims are not
verified by this function.
"""
 decision=timestamp(decision_at);chosen={}
 for r in records:
  required={'entity','field','period_end','available_at','value','source'}
  if not isinstance(r,dict) or not required.issubset(r) or any(r[k] is None for k in required):raise ValueError('missing mandatory source or timing field')
  if any(not isinstance(r[k],str) or not r[k].strip() for k in ['entity','field','period_end','source']):raise ValueError('empty source or key')
  period=datetime.fromisoformat(r['period_end']).date();at=timestamp(r['available_at']);key=(r['entity'],r['field'],period.isoformat())
  if at>decision:continue
  if key in chosen and at==chosen[key][0] and r['value']!=chosen[key][1]['value']:raise ValueError('conflicting same-time vintages')
  if key not in chosen or at>chosen[key][0]:chosen[key]=(at,dict(r))
 return [chosen[k][1] for k in sorted(chosen)]
