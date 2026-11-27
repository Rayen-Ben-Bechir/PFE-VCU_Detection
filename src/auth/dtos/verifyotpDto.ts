import { IsEmail, IsString } from 'class-validator';

export class verifyOTPDto {
  @IsString()
  otpCode: string;
}
