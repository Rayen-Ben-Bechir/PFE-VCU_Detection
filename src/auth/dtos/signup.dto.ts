import { IsEmail, IsNotEmpty, IsIn, IsOptional, IsString, Matches, MinLength} from 'class-validator';

export class SignupDto {
 @IsString()
 @IsNotEmpty()
 name: string;

 @IsEmail({}, { message: 'Invalid email format' })
 @IsNotEmpty()
 email: string;

 @IsString()
 @MinLength(6)
 @IsNotEmpty()
 @Matches(/^(?=.*[0-9])/, { message: 'Password must contain at least one number' })
 password: string;

 @IsString()
 @IsNotEmpty()
 @Matches(/^[0-9]{8,15}$/, { message: 'Phone number must be valid and contain 8-15 digits' })
 phoneNumber: string;

 @IsOptional()
 @IsString()
 @IsIn(['Tunis', 'Ariana', 'Ben Arous', 'Manouba', 'Nabeul', 'Zaghouan', 'Bizerte', 'Beja', 'Jendouba',
        'Kef', 'Siliana', 'Sousse', 'Monastir', 'Mahdia', 'Sfax', 'Kairouan', 'Kasserine', 'Sidi Bouzid',
        'Gabes', 'Mednine', 'Tataouine', 'Gafsa', 'Tozeur', 'Kebili', 'Null'], { message: 'Region must be a valid Tunisian governorate' })
 region: string;

 @IsOptional()
 @IsString()
 @IsNotEmpty()
 @IsIn(['Controleur', 'Admin'], { message: 'Role must be one of the following: Controleur, Admin' })
 role: string;
 
 @IsOptional()
 @IsString()
 image: string;
}