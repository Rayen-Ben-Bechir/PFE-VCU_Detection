import {
  Injectable,
  CanActivate,
  ExecutionContext,
  UnauthorizedException,
  Logger,
} from '@nestjs/common';
import { JwtService } from '@nestjs/jwt';
import { Observable } from 'rxjs';
import { Request } from 'express';

@Injectable()
export class AuthenticationGuard implements CanActivate {
  constructor(private jwtService: JwtService) {}

  canActivate(
    context: ExecutionContext,
  ): boolean | Promise<boolean> | Observable<boolean> {
    const request = context.switchToHttp().getRequest();
    const token = this.extractTokenFromHeader(request);

    if (!token) {
      throw new UnauthorizedException('Invalid token');
    }

    try {
      const payload = this.jwtService.verify(token);
      request.userId = this.extractUserId(payload);
      request.userRole = payload.role ?? payload.userRole;
      request.user = payload;
    } catch (e) {
      Logger.warn('Rejected invalid authentication token');
      throw new UnauthorizedException('Invalid Token');
    }
    return true;
  }

  private extractUserId(payload: any): string | undefined {
    return payload?.user_id ?? payload?.userId ?? payload?.sub ?? payload?.id ?? payload?._id;
  }

  private extractTokenFromHeader(request: Request): string | undefined {
    const [scheme, token] = request.headers.authorization?.split(' ') ?? [];
    return scheme === 'Bearer' && token ? token : undefined;
  }
}
