import test from 'node:test';
import assert from 'node:assert/strict';
import {fetchStats, streaks} from './sync.mjs';
const now = new Date('2026-12-18T09:00:00Z');
const days = [
  {date:'2026-12-12',count:1},{date:'2026-12-14',count:3},{date:'2026-12-15',count:0},
  {date:'2026-12-16',count:2},{date:'2026-12-17',count:1},{date:'2026-12-18',count:0},
];

test('calendar has an active two-day streak even before the first contribution today', ()=>{
  assert.deepEqual(streaks(days, now),{longest:2,currentStreak:2});
  assert.deepEqual(streaks(days,new Date('2026-12-19T09:00:00Z')),{longest:2,currentStreak:0});
});
test('a missing date breaks a streak',()=>{
  assert.equal(streaks(days.slice(0,2),now).longest,1);
});
const repos = [{fork:false,private:false,stargazers_count:9},{fork:true,private:false,stargazers_count:7}];
const mock = (graphql, failRest=false) => async url => ({
  ok:!failRest,status:503,json:async()=>url.endsWith('graphql') ? graphql : url.includes('/repos?') ? repos : {public_repos:2,followers:5},
});
test('successful GraphQL refresh computes both streaks and excludes fork stars',async()=>{
  const result = await fetchStats({username:'test',token:'test',now,fetcher:mock({
    data:{user:{contributionsCollection:{contributionCalendar:{totalContributions:7,weeks:[{contributionDays:days.map(day=>({date:day.date,contributionCount:day.count}))}]}}}},
  })});
  assert.equal(result.stars,9);
  assert.equal(result.currentStreak,2);
  assert.equal(result.longest,2);
  assert.equal(result.calendarUpdated,now.toISOString());
});
test('partial API failure keeps the previous calendar and its timestamp',async()=>{
  const result = await fetchStats({username:'test',token:'test',now,fetcher:mock({errors:[{}]}),warn:()=>{},
    previous:{days,updated:'2026-12-17T09:00:00Z',total:7,longest:2}});
  assert.equal(result.calendarStale,true);
  assert.equal(result.calendarUpdated,'2026-12-17T09:00:00Z');
  assert.equal(result.total,7);
  assert.deepEqual(result.days,days);
});
test('REST failure rejects without returning replacement data',async()=>{
  await assert.rejects(fetchStats({username:'test',now,fetcher:mock({},true)}), /HTTP 503/);
});
