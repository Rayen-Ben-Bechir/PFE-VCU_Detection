import { IsEmail, IsIn, IsOptional, IsString, Matches, MinLength } from 'class-validator';

export class UpdateProfileDto {
 @IsOptional()
 @IsString()
 userId?: string;

 @IsOptional()
 @IsString()
 @MinLength(6)
 @Matches(/^(?=.*[0-9])/, { message: 'Password must contain at least one number' })
 password?: string;

 @IsOptional()
 @IsString()
 name?: string;

 @IsOptional()
 @IsEmail({}, { message: 'Invalid email format' })
 email?: string;

 @IsOptional()
 @IsString()
 @Matches(/^[0-9]{8,15}$/, { message: 'Phone number must be valid and contain 8-15 digits' })
 phoneNumber?: string;

 @IsOptional()
 @IsString()
 @IsIn(['Tunis', 'Ariana', 'Ben Arous', 'Manouba', 'Nabeul', 'Zaghouan', 'Bizerte', 'Beja', 'Jendouba',
        'Kef', 'Siliana', 'Sousse', 'Monastir', 'Mahdia', 'Sfax', 'Kairouan', 'Kasserine', 'Sidi Bouzid',
        'Gabes', 'Mednine', 'Tataouine', 'Gafsa', 'Tozeur', 'Kebili'], { message: 'Region must be a valid Tunisian governorate' })
 region?: string;

 @IsOptional()
 @IsString()
 @IsIn(['Controleur'], { message: 'Role must be : Controleur' })
 role?: string;

 @IsOptional()
 @IsString()
 image?: string;
}