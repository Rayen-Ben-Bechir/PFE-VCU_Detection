import { Test, TestingModule } from '@nestjs/testing';
import { JwtService } from '@nestjs/jwt';
import { AuthController } from '../src/auth/auth.controller';
import { AuthService } from '../src/auth/auth.service';
import { AuthenticationGuard } from '../src/guards/authentication.guard';

describe('AuthController (e2e smoke)', () => {
  let controller: AuthController;
  let authService: jest.Mocked<Partial<AuthService>>;

  beforeEach(async () => {
    const moduleFixture: TestingModule = await Test.createTestingModule({
      controllers: [AuthController],
      providers: [
        {
          provide: AuthService,
          useValue: {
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
          },
        },
        { provide: JwtService, useValue: { verify: jest.fn() } },
        { provide: AuthenticationGuard, useValue: { canActivate: jest.fn(() => true) } },
      ],
    }).compile();

    controller = moduleFixture.get<AuthController>(AuthController);
    authService = moduleFixture.get(AuthService);
  });

  it('signs up a user through the service', async () => {
    const payload = { email: 'user@example.com' };
    authService.signup = jest.fn().mockResolvedValue({ id: 'user-1', ...payload });

    await expect(controller.signUp(payload as any)).resolves.toEqual({ id: 'user-1', ...payload });
  });

  it('logs in a user through the service', async () => {
    authService.login = jest.fn().mockResolvedValue({ accessToken: 'a', refreshToken: 'r' });

    await expect(controller.login({ email: 'user@example.com', password: 'secret' } as any)).resolves.toEqual({ accessToken: 'a', refreshToken: 'r' });
  });
});
