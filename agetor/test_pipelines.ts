// Validate against the installed Agetor grammar without starting tasks or a core.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
const source = process.env.AGETOR_SOURCE || resolve(import.meta.dir, '../../agetor');
const { validatePipelineGraph, resolveNextSteps } = await import(resolve(source, 'src/shared/pipeline.ts'));
for (const workflow of ['routine', 'design']) {
  const p = JSON.parse(readFileSync(resolve(import.meta.dir, 'pipelines', workflow + '.json'), 'utf8'));
  const result = validatePipelineGraph(p.graph);
  assert.equal(result.ok, true, JSON.stringify(result));
  const g = result.graph;
  const visited = new Set<string>();
  let paths = 0;
  function walk(id: string, history: string[]) {
    assert(!history.includes(id), 'unexpected cycle');
    const trail = [...history, id];
    assert(trail.length <= p.maxSteps, 'cap cuts off allowed route');
    assert(trail.filter(x => x.startsWith('implement-')).length <= 3);
    visited.add(id);
    const step = g.steps.find((s: any) => s.id === id);
    assert.equal(step.transition, 'choose');
    assert.deepEqual(step.subagents.profileIds, []);
    const edges = g.edges.filter((e: any) => e.from === id);
    if (!edges.length) {
      assert.equal(id, 'ready');
      assert(trail.some(x => x.startsWith('verify-')));
      if (workflow === 'design') assert(trail.some(x => x.startsWith('review-')));
      paths++;
    }
    for (const e of edges) {
      const routed = resolveNextSteps(g, id, { next: e.to });
      assert.deepEqual(routed, {kind: 'steps', stepIds: [e.to]});
      walk(e.to, trail);
    }
  }
  walk(g.startStepId, []);
  assert.equal(visited.size, g.steps.length);
  for (const id of ['verify-2', ...(workflow === 'design' ? ['review-2'] : [])]) {
    assert(g.steps.find((s: any) => s.id === id).instructions.includes('status=blocked'));
    assert(!g.edges.some((e: any) => e.from === id && e.to.startsWith('implement-')));
  }
  console.log(`PASS ${workflow}: upstream grammar, all ${paths} success routes, no cycles, at most two corrections`);
}
