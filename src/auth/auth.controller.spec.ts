import { Test, TestingModule } from '@nestjs/testing';
import { JwtService } from '@nestjs/jwt';
import { AuthController } from './auth.controller';
import { AuthService } from './auth.service';
import { AuthenticationGuard } from '../guards/authentication.guard';

describe('AuthController', () => {
  let controller: AuthController;
  const authService = {
    signup: jest.fn(),
    login: jest.fn(),
    updateUser: jest.fn(),
    DeleteUser: jest.fn(),
    refreshTokens: jest.fn(),
    getuser: jest.fn(),
    getalluser: jest.fn(),
    changePassword: jest.fn(),
    forgotPassword: jest.fn(),
    resetPassword: jest.fn(),
  };

  beforeEach(async () => {
    const module: TestingModule = await Test.createTestingModule({
      controllers: [AuthController],
      providers: [
        { provide: AuthService, useValue: authService },
        { provide: JwtService, useValue: { verify: jest.fn() } },
        { provide: AuthenticationGuard, useValue: { canActivate: jest.fn(() => true) } },
      ],
    }).compile();

    controller = module.get<AuthController>(AuthController);
    jest.clearAllMocks();
  });

  it('delegates signup to auth service', async () => {
    authService.signup.mockResolvedValue({ id: 'user-1' });

    await expect(controller.signUp({ email: 'user@example.com' } as any)).resolves.toEqual({ id: 'user-1' });
    expect(authService.signup).toHaveBeenCalledWith({ email: 'user@example.com' });
  });

  it('delegates change password with request user id', async () => {
    authService.changePassword.mockResolvedValue(undefined);

    await controller.changePassword({ oldPassword: 'old', newPassword: 'new' } as any, { userId: 'user-1' });

    expect(authService.changePassword).toHaveBeenCalledWith('user-1', 'old', 'new');
  });
});