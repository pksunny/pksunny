import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const file = path.join(root, 'assets/github-data.json');
const query = 'query($login:String!,$from:DateTime!,$to:DateTime!){user(login:$login){contributionsCollection(from:$from,to:$to){contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}';
const isoDay = d => d.toISOString().slice(0, 10);
const shiftDays = (d, count) => new Date(d.getTime() + count * 86_400_000);

export function streaks(days, now) {
  const byDate = new Map(days.map(({date, count}) => [date, count]));
  const dates = [...byDate.keys()].sort();
  let longest = 0, run = 0, prev;
  for (const date of dates) {
    const t = Date.parse(date);
    if (t - prev !== 86_400_000) run = 0;
    run = byDate.get(date) > 0 ? run + 1 : 0;
    longest = Math.max(run, longest);
    prev = t;
  }
  let check = byDate.get(isoDay(now)) > 0 ? now : shiftDays(now, -1);
  let currentStreak = 0;
  while (byDate.get(isoDay(check)) > 0) {
    currentStreak++;
    check = shiftDays(check, -1);
  }
  return {longest, currentStreak};
}

export async function fetchStats({username, previous = {}, fetcher = fetch, token, now = new Date(), warn = console.warn}) {
  const headers = {
    Accept: 'application/vnd.github+json',
    'User-Agent': 'profile-cards',
    'X-GitHub-Api-Version': '2022-11-28',
    ...(token ? {Authorization: 'Bearer '+token} : {}),
  };
  const get = async (url, opts = {}) => {
    const response = await fetcher(url, {...opts,headers:{...headers,...opts.headers},signal:AbortSignal.timeout(25000)});
    if (!response.ok) throw new Error('GitHub API HTTP '+response.status);
    return response.json();
  };
  const login = encodeURIComponent(username);
  const user = await get('https://api.github.com/users/'+login);
  let stars = 0;
  for (let page = 1;; page++) {
    const repos = await get('https://api.github.com/users/'+login+'/repos?type=owner&per_page=100&page='+page);
    stars += repos.filter(repo => !repo.fork && !repo.private).reduce((sum, repo) => sum+repo.stargazers_count, 0);
    if (repos.length < 100) break;
  }
  const data = {repos:user.public_repos,stars,followers:user.followers,updated:now.toISOString()};
  if (token) {
    try {
      const result = await get('https://api.github.com/graphql', {
        method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({query,variables:{login:username,from:shiftDays(now,-364).toISOString(),to:now.toISOString()}}),
      });
      const cal = result.data?.user?.contributionsCollection?.contributionCalendar;
      if (result.errors || !cal?.weeks) throw new Error('Contribution calendar unavailable');
      const days = cal.weeks.flatMap(week=>week.contributionDays)
        .map(day=>({date:day.date,count:day.contributionCount}))
        .sort((a,b)=>a.date.localeCompare(b.date));
      if (!days.length || !Number.isInteger(cal.totalContributions)) throw new Error('Contribution calendar empty or malformed');
      return {...data,days,total:cal.totalContributions,...streaks(days,now),calendarUpdated:now.toISOString()};
    } catch (error) {
      warn('Calendar not refreshed: '+error.message);
    }
  }
  if (previous.days?.length) {
    const updated = previous.calendarUpdated ?? previous.updated;
    const recorded = updated ? new Date(updated) : null;
    return {
      ...data, days:previous.days,total:previous.total,
      longest:previous.longest ?? (recorded && streaks(previous.days,recorded).longest),
      currentStreak:previous.currentStreak ?? (recorded && streaks(previous.days,recorded).currentStreak),
      calendarUpdated:updated,calendarStale:true,
    };
  }
  return {...data,calendarStale:true};
}

async function main() {
  const {username} = JSON.parse(fs.readFileSync(path.join(root,'profile.json')));
  let previous = {};
  try { previous = JSON.parse(fs.readFileSync(file)); } catch {}
  try {
    const data = await fetchStats({username,previous,token:process.env.PROFILE_STATS_TOKEN || process.env.GITHUB_TOKEN});
    fs.writeFileSync(file,JSON.stringify(data,null,2)+'\n');
    console.log('Public data saved; calendar '+(data.calendarStale ? 'not refreshed.' : 'refreshed.'));
  } catch (error) {
    console.error('Sync failed; existing assets preserved:', error.message);
    process.exitCode = 1;
  }
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) await main();
