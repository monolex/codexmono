const fs = require('fs');
const { createHash } = require('crypto');
const { fonts } = require('../index.js');

const marker = Buffer.from([0, 3]);
const chunks = new Map();
const files = {};
let offset = 0;
const output = fs.openSync('fonts/ttf.bin', 'w');

for (const { ttf } of Object.values(fonts)) {
    const bytes = fs.readFileSync(ttf);
    const ranges = files[ttf] = [];
    let start = 0;
    while (start < bytes.length) {
        const boundary = bytes.indexOf(marker, start + 1024);
        const end = boundary < 0 ? bytes.length : boundary;
        const chunk = bytes.subarray(start, end);
        const key = createHash('sha256').update(chunk).digest('hex');
        if (!chunks.has(key)) {
            fs.writeFileSync(output, chunk);
            chunks.set(key, [offset, offset + chunk.length]);
            offset += chunk.length;
        }
        ranges.push(chunks.get(key));
        start = end;
    }
}
fs.closeSync(output);
fs.writeFileSync('fonts/ttf.json', JSON.stringify(files));
