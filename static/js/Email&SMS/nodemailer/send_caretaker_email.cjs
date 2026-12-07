const fs = require('node:fs');
const { sendEmail } = require('./node-mailer');

async function main() {
    const { recipient, subject, body } = JSON.parse(fs.readFileSync(0, 'utf8'));
    await sendEmail({
        to: { name: '', address: recipient },
        subject,
        text: body,
    });
}

main().catch(() => {
    process.exitCode = 1;
});
