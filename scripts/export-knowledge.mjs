import { mkdir, writeFile } from 'node:fs/promises';
import { propositions, conclusions, initialRules, exclusions } from '../dist/data.js';
import { groups, articles, faqs } from '../dist/catalog.js';
await mkdir(new URL('../knowledge/', import.meta.url), { recursive: true });
await writeFile(new URL('../knowledge/catalog.json', import.meta.url), JSON.stringify({version:1,propositions,conclusions,rules:initialRules,exclusions,groups,articles,faqs},null,2)+'\n','utf8');
console.log('Exported knowledge/catalog.json for Python runtime.');
