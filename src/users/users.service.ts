import { Injectable, NotFoundException } from '@nestjs/common';
import { InjectModel } from '@nestjs/mongoose';
import { Model } from 'mongoose';
import { User } from './schemas/user.schema';

@Injectable()
export class UsersService {
  constructor(@InjectModel(User.name) private readonly userModel: Model<User>) {}

  async findByEmail(email: string) {
    return this.userModel.findOne({ email });
  }

  async findById(id: string) {
    return this.userModel.findById(id);
  }

  async create(data: Partial<User>) {
    return this.userModel.create(data);
  }

  async findAll(): Promise<Record<string, unknown>[]> {
    return this.userModel.find().select('-password').lean() as Promise<Record<string, unknown>[]>;
  }

  async updateProfile(id: string, data: Partial<User>) {
    const user = await this.findById(id);
    if (!user) throw new NotFoundException('User not found');
    Object.assign(user, data);
    await user.save();
    return this.toPublicProfile(user);
  }

  async delete(id: string) {
    const user = await this.userModel.findByIdAndDelete(id);
    if (!user) throw new NotFoundException('User not found');
  }

  toPublicProfile(user: User | Record<string, any>) {
    const value = typeof (user as any).toObject === 'function' ? (user as any).toObject() : user;
    const { password, ...profile } = value as Record<string, any>;
    return profile;
  }
}
