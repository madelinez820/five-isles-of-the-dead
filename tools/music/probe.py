import sys,glob,numpy as np,soundfile as sf
R=sys.argv[1]+"/"
def bands(m,sr):
    X=np.abs(np.fft.rfft(m*np.hanning(len(m))))**2;f=np.fft.rfftfreq(len(m),1/sr);return X,f
print("timpani: strongest partials 60-260 Hz (as midi)")
for p in sorted(glob.glob(R+"Percussion/Timpani/*v[134]_rr1*")+glob.glob(R+"Percussion/Timpani/Rolls/*")):
    x,sr=sf.read(p);m=x.mean(1) if x.ndim>1 else x;o=int(np.argmax(abs(m)>abs(m).max()*.1));s=m[o+4000:o+4000+sr];n=2**19
    X=np.abs(np.fft.rfft(s*np.hanning(len(s)),n));f=np.fft.rfftfreq(n,1/sr);k=(f>55)&(f<320);X=X*k;out=[]
    for _ in range(4):
        i=X.argmax();out.append("%.1f(%.0f)"%(69+12*np.log2(f[i]/440),20*np.log10(X[i]/ (X.max() if not out else ref)+1e-9)));ref=ref if len(out)>1 else X[i];X[abs(f-f[i])<6]=0
    print(p.split("/")[-1],len(m)/sr,"pk %.3f"%abs(m).max(),out)
print("noise: energy 9-16k relative to total in sustain, dB; and pre/tail floor")
for d in ["Strings/Violin Section/susVib","Strings/Viola Section/susvib","Strings/Cello Section/susvib","Strings/Solo Contrabass/SusVib","Brass/F Horn/sus","Brass/F Horn/mute","Brass/Tuba/sus","Brass/Tenor Trombone/sus","Woodwinds/Bassoon/sus","Woodwinds/Clarinet/susLong"]:
    for v in("_v1","_v2","_v3"):
        r=[]
        for p in glob.glob(R+d+"/*"+v+"*"):
            x,sr=sf.read(p);m=x.mean(1) if x.ndim>1 else x;s=m[sr:3*sr];X,f=bands(s,sr);h=X[(f>9000)&(f<16000)].sum()/X.sum();t=m[-sr//20:];r.append((10*np.log10(h),10*np.log10((t**2).mean()/(s**2).mean()+1e-12)))
        if r:print(d,v,"HF med %.0f worst %.0f | tail med %.0f worst %.0f"%(np.median([a for a,_ in r]),max(a for a,_ in r),np.median([b for _,b in r]),max(b for _,b in r)))
