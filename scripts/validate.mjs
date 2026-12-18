import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
const child=spawnSync(process.env.PYTHON || 'python3',[fileURLToPath(new URL('./validate.py', import.meta.url)),...process.argv.slice(2)],{stdio:'inherit'});
if (child.error) console.error(child.error.message);
process.exitCode=child.status ?? 1;
