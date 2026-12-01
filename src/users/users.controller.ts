import { Controller, Delete, Get, Param, Put, UseGuards, Body, ForbiddenException } from '@nestjs/common';
import { UsersService } from './users.service';
import { AuthenticationGuard } from '../guards/authentication.guard';
import { CurrentUser } from '../common/auth/current-user.decorator';
import { Roles } from '../common/auth/roles.decorator';
import { RolesGuard } from '../common/auth/roles.guard';
import { UpdateProfileDto } from '../auth/dtos/updateprofile.dto';
import * as bcrypt from 'bcrypt';

@Controller('users')
@UseGuards(AuthenticationGuard, RolesGuard)
export class UsersController {
  constructor(private readonly usersService: UsersService) {}

  @Get('me')
  async me(@CurrentUser() user: { userId: string }) {
    const account = await this.usersService.findById(user.userId);
    if (!account) return null;
    return this.usersService.toPublicProfile(account);
  }

  @Get()
  @Roles('Admin')
  findAll(): Promise<Record<string, unknown>[]> {
    return this.usersService.findAll();
  }

  @Get(':id')
  async findOne(@Param('id') id: string, @CurrentUser() currentUser: any) {
    this.ensureOwnerOrAdmin(id, currentUser);
    const user = await this.usersService.findById(id);
    if (!user) return null;
    return this.usersService.toPublicProfile(user);
  }

  @Put(':id')
  async update(
    @Param('id') id: string,
    @Body() dto: UpdateProfileDto,
    @CurrentUser() currentUser: any,
  ) {
    this.ensureOwnerOrAdmin(id, currentUser);
    const { password, role, userId, ...profile } = dto;
    if (profile.email) {
      const existing = await this.usersService.findByEmail(profile.email);
      if (existing && String(existing._id) !== id) {
        throw new ForbiddenException('Email already in use');
      }
    }
    const update: Record<string, unknown> = profile;
    if (password) update.password = await bcrypt.hash(password, 10);
    // Roles may only be changed by a dedicated administrator workflow, never by profile updates.
    return this.usersService.updateProfile(id, update);
  }

  @Delete(':id')
  async remove(@Param('id') id: string, @CurrentUser() currentUser: any) {
    this.ensureOwnerOrAdmin(id, currentUser);
    await this.usersService.delete(id);
    return { message: 'User deleted' };
  }

  private ensureOwnerOrAdmin(id: string, currentUser: any) {
    if (String(currentUser.userId) !== id && currentUser.role !== 'Admin') {
      throw new ForbiddenException('You can only manage your own profile');
    }
  }
}
