import { createParamDecorator, ExecutionContext } from '@nestjs/common';

/** The authenticated JWT payload, attached by AuthenticationGuard. */
export const CurrentUser = createParamDecorator(
  (_data: unknown, context: ExecutionContext) =>
    context.switchToHttp().getRequest().user,
);
