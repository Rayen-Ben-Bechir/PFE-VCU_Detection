import { BadRequestException, InternalServerErrorException, NotFoundException, UnauthorizedException } from '@nestjs/common';
import { Test, TestingModule } from '@nestjs/testing';
import { JwtService } from '@nestjs/jwt';
import { getModelToken } from '@nestjs/mongoose';
import { AuthService } from './auth.service';
import { User } from './schemas/user.schema';
import { RefreshToken } from './schemas/refresh-token.schema';
import { ResetToken } from './schemas/reset-token.schema';
import { OTPToken } from './otptoken.schema';
import { EmailService } from '../services/email/email.service';

jest.mock('bcrypt', () => ({
  hash: jest.fn(),
  compare: jest.fn(),
}));

jest.mock('uuid', () => ({
  v4: jest.fn(() => 'refresh-token-1'),
}));

jest.mock('nanoid', () => ({
  nanoid: jest.fn(() => 'reset-token-1'),
}));

describe('AuthService', () => {
  let service: AuthService;
  const bcrypt = jest.requireMock('bcrypt');

  const userModel = {
    findOne: jest.fn(),
    findById: jest.fn(),
    create: jest.fn(),
    find: jest.fn(),
    findByIdAndDelete: jest.fn(),
  };

  const refreshTokenModel = {
    findOne: jest.fn(),
    updateOne: jest.fn(),
  };

  const resetTokenModel = {
    create: jest.fn(),
    findOneAndDelete: jest.fn(),
  };

  const jwtService = {
    sign: jest.fn(() => 'access-token-1'),
  };

  const emailService = {
    sendEmail: jest.fn(),
  };

  const otpTokenModel = {};

  beforeEach(async () => {
    const module: TestingModule = await Test.createTestingModule({
      providers: [
        AuthService,
        { provide: JwtService, useValue: jwtService },
        { provide: EmailService, useValue: emailService },
        { provide: getModelToken(User.name), useValue: userModel },
        { provide: getModelToken(RefreshToken.name), useValue: refreshTokenModel },
        { provide: getModelToken(ResetToken.name), useValue: resetTokenModel },
        { provide: getModelToken(OTPToken.name), useValue: otpTokenModel },
      ],
    }).compile();

    service = module.get<AuthService>(AuthService);
    jest.clearAllMocks();
  });

  it('rejects signup when email already exists', async () => {
    userModel.findOne.mockResolvedValue({ email: 'user@example.com' });

    await expect(service.signup({ email: 'user@example.com' } as any)).rejects.toBeInstanceOf(BadRequestException);
  });

  it('logs in and returns tokens for valid credentials', async () => {
    userModel.findOne.mockResolvedValue({ _id: 'user-1', name: 'User', password: 'hashed-password' });
    bcrypt.compare.mockResolvedValue(true);
    refreshTokenModel.updateOne.mockResolvedValue(undefined);

    const result = await service.login({ email: 'user@example.com', password: 'secret' } as any);

    expect(result).toEqual({
      accessToken: 'access-token-1',
      refreshToken: 'refresh-token-1',
      userId: 'user-1',
      name: 'User',
    });
  });

  it('throws when changing password for missing user', async () => {
    userModel.findById.mockResolvedValue(null);

    await expect(service.changePassword('missing', 'old', 'new')).rejects.toBeInstanceOf(NotFoundException);
  });

  it('sends a reset email when the user exists', async () => {
    userModel.findOne.mockResolvedValue({ _id: 'user-1', email: 'user@example.com' });
    resetTokenModel.create.mockResolvedValue(undefined);

    await expect(service.forgotPassword('user@example.com')).resolves.toEqual({ message: 'If this user exists, they will receive an email' });
    expect(emailService.sendEmail).toHaveBeenCalledWith({
      recipients: ['user@example.com'],
      subject: 'Password Reset Request',
      html: '<p>You requested a password reset. Click the link below to reset your password:</p><p><a href="http://localhost:5173/reset-password?token=reset-token-1">Reset Password</a></p>',
    });
  });

  it('throws on reset password when token is invalid', async () => {
    resetTokenModel.findOneAndDelete.mockResolvedValue(null);

    await expect(service.resetPassword('new-password', 'bad-token')).rejects.toBeInstanceOf(UnauthorizedException);
  });

  it('throws when refreshing with an invalid token', async () => {
    refreshTokenModel.findOne.mockResolvedValue(null);

    await expect(service.refreshTokens('bad-token')).rejects.toBeInstanceOf(UnauthorizedException);
  });

  it('returns all users from the model', async () => {
    userModel.find.mockResolvedValue([{ _id: 'user-1' }]);

    await expect(service.getalluser()).resolves.toEqual([{ _id: 'user-1' }]);
  });

  it('deletes a user by id', async () => {
    userModel.findByIdAndDelete.mockResolvedValue({ _id: 'user-1' });

    await expect(service.DeleteUser('user-1')).resolves.toEqual({ _id: 'user-1' });
  });
});
