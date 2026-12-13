import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {calculate,parseScenario} from '../web_planner.mjs';
const d=JSON.parse(readFileSync(new URL('../demo.json',import.meta.url)));
for(const s of d.scenarios)test('Python reference parity: '+s.name,()=>{
 const a=calculate({width:s.grid.width,height:s.grid.height,walls:s.grid.walls,starts:s.starts,tasks:s.tasks,energy:s.reports[0].trace[0].energy,fault:s.fault}).scenarios[0];
 for(let i=0;i<3;i++){const {initial_plan_cost,elapsed_ms,...r}=a.reports[i];assert.deepEqual(r,s.reports[i]);assert.ok(elapsed_ms>=0);}
});
test('fault free and custom walls',()=>{const a=calculate({width:4,height:4,walls:[[1,1]],starts:[[0,0],[0,3]],tasks:[[3,0],[3,3]],energy:[100,100],fault:null}).scenarios[0];assert.equal(a.reports[0].completed,2);assert.equal(a.reports[1].completed,2);assert.equal(a.reports[0].initial_plan_cost,6);});
test('invalid scenario bounds',()=>{const x={width:4,height:4,walls:[],starts:[[0,0]],tasks:[[3,0]],energy:[100],fault:null};for(const p of [{width:17},{starts:[[4,0]]},{walls:[[0,0]]},{energy:[9]},{fault:[2,1]},{tasks:[[3,0],[2,0]]}])assert.throws(()=>parseScenario({...x,...p}));});
