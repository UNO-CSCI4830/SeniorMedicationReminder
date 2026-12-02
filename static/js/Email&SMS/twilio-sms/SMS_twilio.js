require('dotenv').config();
//const twilio = require('twilio');
const { get_users_id } = require('../users');

// Initialize the Twilio client using your environment variables
const account_SID = process.env.TWILIO_ACCOUNT_SID;
const auth_TOKEN = process.env.TWILIO_AUTH_TOKEN;
const client = require('twilio')(account_SID, auth_TOKEN);



async function sendSMS() {
  try {
    const contacts = get_users_id();
    for (const contact of contacts){

      //Only certain phonenumbers can recieve messages. If you want to add yours please let Jacob know.
      const phone = '+' + contact.phone;
      await client.messages.create({
        from: process.env.TWILIO_NUMBER,
        to: phone,         // The recipient's mobile number (must include country code)
        body: 'sms_appointment_reminders'
      });
    print(phone)
    console.log(`Text sent to ${contact.phone}`);
    }
  } catch (error) {
        console.log('Code:', error.code);
}
}
if (!account_SID || !auth_TOKEN) {
  throw new Error('Missing Twilio credentials in .env');
}
sendSMS();