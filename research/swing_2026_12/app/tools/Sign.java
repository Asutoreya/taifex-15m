import com.android.apksig.*;import java.io.*;import java.security.*;import java.security.cert.X509Certificate;import java.util.*;
/** Sign <in> <out> <keystore.p12> <password>：v2＋v3 簽章並對齊，簽完馬上驗證 */
public class Sign{public static void main(String[] a)throws Exception{KeyStore k=KeyStore.getInstance("PKCS12");try(InputStream i=new FileInputStream(a[2])){k.load(i,a[3].toCharArray());}
 String n=k.aliases().nextElement();X509Certificate c=(X509Certificate)k.getCertificate(n);
 ApkSigner.SignerConfig s=new ApkSigner.SignerConfig.Builder("swing",(PrivateKey)k.getKey(n,a[3].toCharArray()),List.of(c)).build();
 new ApkSigner.Builder(List.of(s)).setInputApk(new File(a[0])).setOutputApk(new File(a[1])).setV1SigningEnabled(false).setV2SigningEnabled(true).setV3SigningEnabled(true).setMinSdkVersion(26).build().sign();
 ApkVerifier.Result r=new ApkVerifier.Builder(new File(a[1])).setMinCheckedPlatformVersion(26).build().verify();
 System.out.println("簽章驗證 "+r.isVerified()+" v2="+r.isVerifiedUsingV2Scheme()+" v3="+r.isVerifiedUsingV3Scheme()+" 錯誤="+r.getErrors()+" 警告="+r.getWarnings());
 System.out.println("憑證 SHA-256 "+HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(c.getEncoded())));if(!r.isVerified())System.exit(1);}}
