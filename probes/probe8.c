// P8: 数字/点号词探测 —— 用 df 共享效应判定 SK 真实分词
#include <CoreServices/CoreServices.h>
#include <stdio.h>

static void ranks(const char *label, CFStringRef text) {
    SKSummaryRef s = SKSummaryCreateWithString(text);
    CFIndex ns = SKSummaryGetSentenceCount(s);
    long ro[32], is[32], ps[32];
    CFIndex got = SKSummaryGetSentenceSummaryInfo(s, ns, ro, is, ps);
    printf("%s: n=%ld ranks(文档序)=", label, (long)ns);
    for (long i = 0; i < got; i++) printf("%ld ", ro[i]);
    printf("\n");
    CFRelease(s);
}

int main(void) {
    // 1位/2位/4位整数是否成词: 成词则 s0 拿第一, 不成词则 s0 无词垫底
    ranks("D1  7x4   ", CFSTR("7 7 7 7. Zebra quokka tapir. Salmon trout cod bass."));
    ranks("D2  12x4  ", CFSTR("12 12 12 12. Zebra quokka tapir. Salmon trout cod bass."));
    ranks("D4  1995x4", CFSTR("1995 1995 1995 1995. Zebra quokka tapir. Salmon trout cod bass."));
    // 小数: 拆开则 s0 与 s1(3)、s2(5) 共享 -> s0 第一; 整词/丢弃则全独立平局 -> s2 第一
    ranks("DEC 3.5   ", CFSTR("3.5 Alpha beta. 3 Gamma delta. 5 Epsilon zeta."));
    // 域名: example.com 拆开则 s0 共享 example/com -> 第一
    ranks("DOM       ", CFSTR("Example.com alpha beta. Example gamma delta. Com epsilon zeta."));
    // 邮箱: 整体则全独立平局 -> s2 第一; @处拆+域名整则 s0 共享 admin 与 example.com -> 第一
    ranks("MAIL      ", CFSTR("Admin@example.com alpha. Admin beta gamma. Example.com delta epsilon."));
    return 0;
}
