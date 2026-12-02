require("dotenv").config();
const nodemailer = require("nodemailer");
const {get_users_id} = require("../users");


const html = `

    <h1>HERE IS YOUR REMINDER TO TAKE YOUR MEDS</h1>
    <p>you're welcome.</p>
`;

// Create a transporter using SMTP
const transporter = nodemailer.createTransport({
    host: 'smtp.gmail.com',
    port: 465,
    secure: true,
    auth: {
        user: process.env.EMAIL_USER,

        //put the email and password for the email here. 
        // Password can only be used for this
        pass: process.env.EMAIL_PASS,
  }
});
async function send_email() {

    const contact_info = get_users_id();

    for (const contact of contact_info) {
        const recipients = [];

        if (contact.email){
            recipients.push(contact.email)
        }

        if (contact.guardian_email) {
            recipients.push(contact.guardian_email)
        }

        const mail_options = {
            from: 'iamerror98@gmail.com',
            //joins both emails into one string
            to: recipients.join(','),
            subject: 'Medication Reminder',
            html: html
        };
        const info = await transporter.sendMail(mail_options);

        console.log(`Email sent to user ${contact.id}`);
        console.log(info.messageId);
        console.log(`Email sent to ${contact.email}`);
        console.log(get_users_id());
    };
    
};


send_email()
    .then(() => {
        console.log("Finished sending reminders.");
    })
    .catch((error) => {
        console.error("Error sending emails:", error);
    });