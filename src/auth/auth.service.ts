import {
  BadRequestException,
  Injectable,
  InternalServerErrorException,
  NotFoundException,
  UnauthorizedException,
 } from '@nestjs/common';
 import { SignupDto } from './dtos/signup.dto';
 import { InjectModel } from '@nestjs/mongoose';
 import { Model } from 'mongoose';
 import * as bcrypt from 'bcrypt';
 import { LoginDto } from './dtos/login.dto';
 import { JwtService } from '@nestjs/jwt';
 import { RefreshToken } from './schemas/refresh-token.schema';
 import { v4 as uuidv4 } from 'uuid';
 import { nanoid } from 'nanoid';
 import { ResetToken } from './schemas/reset-token.schema';
import { EmailService } from '../services/email/email.service';
 import { OTPToken } from './otptoken.schema';
 import { UpdateProfileDto } from './dtos/updateprofile.dto';
 import { UsersService } from '../users/users.service';
 
 
 @Injectable()
export class AuthService {
 constructor(
   @InjectModel(RefreshToken.name)
   private RefreshTokenModel: Model<RefreshToken>,
   @InjectModel(ResetToken.name)
   private ResetTokenModel: Model<ResetToken>,
   private jwtService: JwtService,
  private emailService: EmailService,
   @InjectModel(OTPToken.name)
   private otpToken: Model<OTPToken>,
   private readonly usersService: UsersService,


 ) {}
 
 
  async getalluser(): Promise<Record<string, unknown>[]> {
    return this.usersService.findAll()
 
  }
 
 
 
  async  getuser(id:String) {
    const user = await this.usersService.findById(String(id));
    return user ? this.usersService.toPublicProfile(user) : null;
 
  }
 
  async signup(signupData: SignupDto) {
    const { email, password, name, phoneNumber,region,role, image} = signupData;
 
    //Check if email is in use
    const emailInUse = await this.usersService.findByEmail(email);
    if (emailInUse) {
      throw new BadRequestException('Email already in use');
    }
    //Hash password
    const hashedPassword = await bcrypt.hash(password, 10);
 
    // Create user document and save in mongodb
    await this.usersService.create({
      name,
      email,
      password: hashedPassword,
      phoneNumber,
      region,
      // Public registration never grants administrative access.
      role: 'Controleur',
      image
    });
  }
 
  async login(credentials: LoginDto) {
    const { email, password } = credentials;
    //Find if user exists by email
    const user = await this.usersService.findByEmail(email);
    if (!user) {
      throw new UnauthorizedException('Wrong credentials');
    }
 
    //Compare entered password with existing password
    const passwordMatch = await bcrypt.compare(password, user.password);
    if (!passwordMatch) {
      throw new UnauthorizedException('Wrong credentials');
    }

    //Generate JWT tokens
    const tokens = await this.generateUserTokens(user);
    return {
      ...tokens,
      userId: user._id,
      name: user.name
    };
  }
 
  async changePassword(userId, oldPassword: string, newPassword: string) {
    //Find the user
    const user = await this.usersService.findById(userId);
    if (!user) {
      throw new NotFoundException('User not found...');
    }
 
    //Compare the old password with the password in DB
    const passwordMatch = await bcrypt.compare(oldPassword, user.password);
    if (!passwordMatch) {
      throw new UnauthorizedException('Wrong credentials');
    }
 
    //Change user's password
    const newHashedPassword = await bcrypt.hash(newPassword, 10);
    user.password = newHashedPassword;
    await user.save();
  }
 
  async forgotPassword(email: string) {
    //Check that user exists
    const user = await this.usersService.findByEmail(email);

    if (user) {
      //If user exists, generate password reset link
      const expiryDate = new Date();
      expiryDate.setHours(expiryDate.getHours() + 1);

      const resetToken = nanoid(64);
      await this.ResetTokenModel.create({
        token: resetToken,
        userId: user._id,
        expiryDate,
      });
      //Send the link to the user by email
      await this.emailService.sendPasswordResetEmail(email, resetToken);
    }

    return { message: 'If this user exists, they will receive an email' };
  }
 
  /*async verifyOTP(otpCode: string) {
    // Find a valid OTP document
    const otpToken = await this.otpToken.findOneAndDelete({
      code: otpCode,
      expiryDate: { $gte: new Date() },
      
    });
  
    if (!otpToken) {
      throw new UnauthorizedException('Invalid or expired OTP');
    }
  
    return { message: 'OTP verified successfully', userId: otpToken.userId };
  }*/
 
 
    async resetPassword(newPassword: string, resetToken: string) {
      //Find a valid reset token document
      const token = await this.ResetTokenModel.findOneAndDelete({
        token: resetToken,
        expiryDate: { $gte: new Date() },
      });
  
      if (!token) {
        throw new UnauthorizedException('Invalid link');
      }
  
      //Change user password (MAKE SURE TO HASH!!)
      const user = await this.usersService.findById(String(token.userId));
      if (!user) {
        throw new InternalServerErrorException();
      }
  
      user.password = await bcrypt.hash(newPassword, 10);
      await user.save();
    }
 
  async refreshTokens(refreshToken: string) {
    const token = await this.RefreshTokenModel.findOne({
      token: refreshToken,
      expiryDate: { $gte: new Date() },
    });
 
    if (!token) {
      throw new UnauthorizedException('Refresh Token is invalid');
    }

    const user = await this.usersService.findById(String(token.userId));
    if (!user) {
      throw new UnauthorizedException('User not found');
    }

    return this.generateUserTokens(user);
  }
 
  async generateUserTokens(user: { _id: any; name?: string; email?: string; role?: string }) {
    const userId = user._id?.toString?.() ?? String(user._id);
    const payload = {
      sub: userId,
      user_id: userId,
      userId,
      id: userId,
      _id: userId,
      name: user.name,
      email: user.email,
      role: user.role,
      userRole: user.role,
    };
    const accessToken = this.jwtService.sign(payload, { expiresIn: '10h' });
    const refreshToken = uuidv4();
 
    await this.storeRefreshToken(refreshToken, userId);
    return {
      accessToken,
      refreshToken,
    };
  }
 
  async storeRefreshToken(token: string, userId: string) {
    // Calculate expiry date 3 days from now
    const expiryDate = new Date();
    expiryDate.setDate(expiryDate.getDate() + 3);
 
    await this.RefreshTokenModel.updateOne(
      { userId },
      { $set: { expiryDate, token } },
      {
        upsert: true,
      },
    );
  }
 
  async updateUser( id:string, updateData: UpdateProfileDto) {
    const { email, password, name, phoneNumber, region, role, image } = updateData;
  
    // Find the user by ID
    const user = await this.usersService.findById(id);
    if (!user) {
      throw new BadRequestException('User not found');
    }
  
    // Check if the email is being updated and already in use by another user
    if (email && email !== user.email) {
      const emailInUse = await this.usersService.findByEmail(email);
      if (emailInUse) {
        throw new BadRequestException('Email already in use');
      }
      user.email = email;
    }
  
    // Hash the password if it is being updated
    if (password) {
      user.password = await bcrypt.hash(password, 10);
    }
  
    // Update other fields if provided
    if (name) user.name = name;
    if (phoneNumber) user.phoneNumber = phoneNumber;
    if (region) user.region = region;
    // Roles must not be changed through a profile update.
    if (image) user.image = image;
  
    // Save updated user document to MongoDB
    await user.save();
    
    return this.usersService.toPublicProfile(user);
  }

  async DeleteUser(id:string) {
    await this.usersService.delete(id);
    return { message: 'User deleted' };
  }
 }
