// P4: 段落评分归属判定
// 句子名次(0起): s2(P1)=0, s0(P0)=1, s1(P0)=2, s3(P1)=3
// 正确聚合: P0=1/2+1/3=0.833, P1=1/1+1/4=1.25 -> P1 胜
// 错位聚合: P0=1/(1+2)+1/(1+0)=1.333, P1=1/(1+1)+1/(1+3)=0.75 -> P0 胜
#include <CoreServices/CoreServices.h>
#include <stdio.h>

int main(void) {
    SKSummaryRef s = SKSummaryCreateWithString(CFSTR(
        "Zebra quokka aardvark tapir. Salmon trout cod.\n\n"
        "Wombat jaguar ocelot cheetah puma. Bass tuna."));
    printf("paragraphs=%ld sentences=%ld\n", (long)SKSummaryGetParagraphCount(s), (long)SKSummaryGetSentenceCount(s));
    long ro[8], is[8];
    CFIndex got = SKSummaryGetParagraphSummaryInfo(s, 2, ro, is);
    printf("paragraph want=2 got=%ld: 段落入选顺序(按文档序)indexInSummary=%ld,%ld 对应名次rank=%ld,%ld\n",
           (long)got, is[0], is[1], ro[0], ro[1]);
    CFStringRef p1 = SKSummaryCopyParagraphSummaryString(s, 1);
    char buf[1024];
    CFStringGetCString(p1, buf, sizeof(buf), kCFStringEncodingUTF8);
    printf("1段摘要 = %s\n", buf);
    printf("(P0=Zebra/Salmon 段, P1=Wombat/Bass 段)\n");
    CFRelease(p1);
    CFRelease(s);
    return 0;
}
