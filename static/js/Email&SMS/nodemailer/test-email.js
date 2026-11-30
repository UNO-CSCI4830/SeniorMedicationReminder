const { send_email } = require('./node-mailer');

async function test() {
    try {
        await send_email();
        console.log("Email testing completed!");
    } catch (error) {
        console.error("Testing failed:", error);
    }
}

test();