import { Body, Controller, Delete, ForbiddenException, Get, Param, Post, Put, Req, UseGuards, UseInterceptors } from '@nestjs/common';
import { AuthService } from './auth.service';
import { SignupDto } from './dtos/signup.dto';
import { LoginDto } from './dtos/login.dto';
import { RefreshTokenDto } from './dtos/refresh-tokens.dto';
import { ChangePasswordDto } from './dtos/change-password.dto';
import { AuthenticationGuard } from '../guards/authentication.guard';
import { ForgotPasswordDto } from './dtos/forgot-password.dto';
import { ResetPasswordDto } from './dtos/reset-password.dto';
import { verifyOTPDto } from './dtos/verifyotpDto';
import { FileInterceptor } from '@nestjs/platform-express';
import { UpdateProfileDto } from './dtos/updateprofile.dto';

@Controller('auth')
export class AuthController {
 constructor(private readonly authService: AuthService) {}

 @Post('signup')
 @UseInterceptors(FileInterceptor('image'))
 async signUp(@Body() signupData: SignupDto) {
   return this.authService.signup(signupData);
 }
  
 @Post('login')
 async login(@Body() credentials: LoginDto) {
   return this.authService.login(credentials);
 }

 @UseGuards(AuthenticationGuard)
 @Put('change-password')
 async changePassword(
   @Body() changePasswordDto: ChangePasswordDto,
   @Req() req,
 ) {
   return this.authService.changePassword(
     req.userId,
     changePasswordDto.oldPassword,
     changePasswordDto.newPassword,
   );
 }

   @Put('reset-password')
   async resetPassword(
     @Body() resetPasswordDto: ResetPasswordDto,
   ) {
     return this.authService.resetPassword(
      resetPasswordDto.newPassword,
      resetPasswordDto.resetToken,
     );
   }

 @Put(':userId')
 @UseGuards(AuthenticationGuard)
 async updateUser(
    @Param('userId') userId: string,
    @Body() updateData: UpdateProfileDto,
    @Req() req,
 ) {
    this.ensureOwnerOrAdmin(userId, req);
    return this.authService.updateUser(userId, updateData);
 }

 @Delete(':userId')
 @UseGuards(AuthenticationGuard)
 async deleteUser(@Param('userId') userId: string, @Req() req) {
    this.ensureOwnerOrAdmin(userId, req);
    return this.authService.DeleteUser(userId);
 }

 @Post('refresh')
 async refreshTokens(@Body() refreshTokenDto: RefreshTokenDto) {
   return this.authService.refreshTokens(refreshTokenDto.refreshToken);
 }

 @UseGuards(AuthenticationGuard)
 @Get('connect/:id')
 async userconnect(@Param('id') id: String, @Req() req) {
   this.ensureOwnerOrAdmin(String(id), req);
   return await this.authService.getuser(id);
 }

 @UseGuards(AuthenticationGuard)
 @Get('connect2')
 async users(@Req() req): Promise<Record<string, unknown>[]> {
   if (req.userRole !== 'Admin') {
     throw new ForbiddenException('Administrator access is required');
   }
   return await this.authService.getalluser();
 }

 @Post('forgot-password')
 async forgotPassword(@Body() forgotPasswordDto: ForgotPasswordDto) {
   return this.authService.forgotPassword(forgotPasswordDto.email);
 }

 private ensureOwnerOrAdmin(userId: string, req: any) {
   if (String(req.userId) !== userId && req.userRole !== 'Admin') {
     throw new ForbiddenException('You can only manage your own profile');
   }
 }

 /*@Post('verify-otp')
 async verfiyotp(@Body() verifyOTPDto: verifyOTPDto) {
   return this.authService.verifyOTP(verifyOTPDto.otpCode);
 }*/

}
