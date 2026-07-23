// P5: 钉死分词规则 —— 大小写 / 单字符词 / 数字 / 摘要拼接符
#include <CoreServices/CoreServices.h>
#include <stdio.h>

static void ranks(const char *label, CFStringRef text) {
    SKSummaryRef s = SKSummaryCreateWithString(text);
    CFIndex ns = SKSummaryGetSentenceCount(s);
    long ro[32], is[32], ps[32];
    CFIndex got = SKSummaryGetSentenceSummaryInfo(s, ns, ro, is, ps);
    printf("%s: n=%ld  ranks(文档序)=", label, (long)ns);
    for (long i = 0; i < got; i++) printf("%ld ", ro[i]);
    printf("\n");
    CFRelease(s);
}

int main(void) {
    // 大小写: 敏感则 s2 第1; 折叠则 s1 第1
    ranks("CASE Apple/apple  ", CFSTR("Apple zebra quokka. Runs wombat jaguar ocelot. apple aardvark tapir lemur."));
    // 单字符词: "A I" 若被索引则 s0 有2词; 若忽略则 s0 为空
    ranks("1CHAR A I        ", CFSTR("A I. Zebra quokka tapir. Salmon trout cod bass."));
    // 数字是否成词: 1995 独占一句 vs 三个2词数字句
    ranks("DIGITS           ", CFSTR("1995 1995 1995 1995. Zebra quokka tapir. Salmon trout cod."));
    // 拼接符: 打印摘要原始字节
    SKSummaryRef s = SKSummaryCreateWithString(CFSTR("Zebra quokka tapir. Salmon trout cod. Wombat jaguar ocelot."));
    CFStringRef sum = SKSummaryCopySentenceSummaryString(s, 2);
    CFDataRef d = CFStringCreateExternalRepresentation(NULL, sum, kCFStringEncodingUTF8, 0);
    printf("JOIN bytes: ");
    for (CFIndex i = 0; i < CFDataGetLength(d); i++) {
        unsigned char c = CFDataGetBytePtr(d)[i];
        if (c == ' ') printf("·"); else putchar(c);
    }
    printf("\n");
    CFRelease(d); CFRelease(sum); CFRelease(s);
    return 0;
}
