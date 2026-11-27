import { Prop, Schema, SchemaFactory } from '@nestjs/mongoose';
import { Document, Schema as MongooseSchema, Types } from 'mongoose';

@Schema({ versionKey: false, timestamps: true })
export class OTPToken extends Document {
  @Prop({ required: true })
  code: string;

  @Prop({ required: true, type: MongooseSchema.Types.ObjectId, ref: 'User' })
  userId: Types.ObjectId; // Use Types.ObjectId for TypeScript compatibility

  @Prop({ required: true })
  email: string;

  @Prop({ required: true })
  expiryDate: Date;
}

export const OTPTokenSchema = SchemaFactory.createForClass(OTPToken);
