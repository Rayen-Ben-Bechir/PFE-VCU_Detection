import { Injectable } from '@nestjs/common';
import * as nodemailer from 'nodemailer';
import { ConfigService } from '@nestjs/config';
import { sendEmailDto } from './dto/email.dto';

@Injectable()
export class EmailService {
  constructor(private readonly configService: ConfigService) {}

  emailTransport() {
    const host =
      this.configService.get<string>('SMTP_HOST') ??
      this.configService.get<string>('MAIL_HOST') ??
      this.configService.get<string>('EMAIL_HOST') ??
      'smtp.gmail.com';
    const port = Number(
      this.configService.get<string>('SMTP_PORT') ??
        this.configService.get<string>('MAIL_PORT') ??
        this.configService.get<string>('PORT') ??
        587,
    );
    const user =
      this.configService.get<string>('SMTP_USER') ??
      this.configService.get<string>('EMAIL_USER');
    const pass =
      (this.configService.get<string>('SMTP_PASS') ??
      this.configService.get<string>('EMAIL_PASS') ??
      this.configService.get<string>('EMAIL_PASSWORD'))?.replace(/\s+/g, '');

    const transporter = nodemailer.createTransport({
      host,
      port,
      secure: port === 465,
      auth: {
        user,
        pass,
      },
    });

    return transporter;
  }

  async sendEmail(dto: sendEmailDto) {
    const { recipients, subject, html } = dto;

    const transport = this.emailTransport();

    const options: nodemailer.SendMailOptions = {
      from:
        this.configService.get<string>('SMTP_FROM') ??
        this.configService.get<string>('EMAIL_FROM') ??
        this.configService.get<string>('SMTP_USER') ??
        this.configService.get<string>('EMAIL_USER'),
      to: recipients,
      subject: subject,
      html: html,
    };
    try {
      await transport.verify();
      await transport.sendMail(options);
      console.log('Email sent successfully');
    } catch (error) {
      console.log('Error sending mail: ', error);
      if (error instanceof Error && /535|EAUTH/i.test(error.message)) {
        console.log(
          'Gmail rejected the login. Use a Google app password for EMAIL_PASS and make sure 2-Step Verification is enabled on the sender account.',
        );
      }
      throw error;
    }
  }

  async sendPasswordResetEmail(to: string, token: string) {
    const resetBaseUrl =
      this.configService.get<string>('RESET_PASSWORD_URL') ??
      'http://localhost:5173/reset-password';

    return this.sendEmail({
      recipients: [to],
      subject: 'Password Reset Request',
      html: `<p>You requested a password reset. Click the link below to reset your password:</p><p><a href="${resetBaseUrl}?token=${token}">Reset Password</a></p>`,
    });
  }
}
