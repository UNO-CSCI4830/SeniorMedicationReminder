const nodemailer = require("nodemailer");
const {get_users_id } = require("../users");


const html = `

    <h1>HERE IS YOUR REMINDER TO TAKE YOUR MEDS</h1>
    <p>you're welcome.</p>
`;

// Create a transporter using SMTP
const authentication_ = nodemailer.createTransport({
    host: 'smtp.gmail.com',
    port: 465,
    secure: true,
    auth: {
        user: 'iamerror98@gmail.com',

        //put the email and password for the email here. 
        // Password can only be used for this
        pass: 'zufn gdxh ingl gbws',
  }
});
async function send_email() {

    const contact_info = get_users_id;

    for (const contact of contact_info) {
        //if (!contact.email) continue;

        let recipients = [];

        if (contact.email){
            recipients.push(contact.email)
        }

        if (contact.guardian_email) {
            recipients.push(contact.guardian_email)
        }

        await transporter.send_email({
            from: 'iamerror98@gmail.com',
            to: recipients.join(','),
            subject: 'Medication Reminder',
            html: html
        });

        console.log(`Email sent to ${contact.email}`);
    };
    
};


authentication_.sendMail(mail_options, (err,info)=> {
    if(err) {
        console.log(err)
    } else {
        console.log(info)
        }
    });