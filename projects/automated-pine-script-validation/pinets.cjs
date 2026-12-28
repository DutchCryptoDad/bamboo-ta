// No data provider. Run only a locally reviewed study passed by the Python driver.
const fs = require("node:fs");
const root = process.argv[2];
const { PineTS } = require(root);
const { version } = require(root + "/package.json");

async function main() {
    const { rows, period, code } = JSON.parse(fs.readFileSync(0, "utf8"));
    const step = rows[1][0] - rows[0][0];
    const bars = rows.map(([openTime, open, high, low, close, volume]) =>
        ({ openTime, closeTime: openTime + step - 1, open, high, low, close, volume }));
    const { plots } = await new PineTS(bars, "FIXTURE", period).run(code);
    const output = rows.map(([time]) => [time, Object.create(null)]);
    for (const [label, plot] of Object.entries(plots)) {
        if (label.startsWith("__")) continue;
        if (plot.data.length !== rows.length) throw Error("Incomplete plot: " + label);
        plot.data.forEach(({time, value}, i) => {
            if (time !== rows[i][0]) throw Error("Misaligned plot: " + label);
            if (value != null && typeof value !== "number" && typeof value !== "boolean")
                throw Error("Unsupported plot: " + label);
            if (value === Infinity || value === -Infinity) throw Error("Infinite plot value");
            output[i][1][label] = value == null || Number.isNaN(value) ? null : Number(value);
        });
    }
    // Check the actual binary64 plot values before JSON serialization.
    // Normalize signed zero (JSON has a single zero), tag missing values separately.
    const hash = require("node:crypto").createHash("sha256");
    const cell = Buffer.alloc(9);
    const labels = Object.keys(output[0][1]);
    for (const [, values] of output) {
        for (const label of labels) {
            const value = values[label];
            cell[0] = Number(value !== null);
            cell.writeDoubleBE(value || 0, 1);
            hash.update(cell);
        }
    }
    process.stdout.write(JSON.stringify({version, rows: output, binary64: hash.digest("hex")}));
}
main().catch(error => { console.error(error.message.slice(0, 250)); process.exitCode = 1; });
