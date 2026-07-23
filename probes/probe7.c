// P7: 决定性探针 —— 大小写折叠 + 单字符词
#include <CoreServices/CoreServices.h>
#include <stdio.h>

static void ranks(const char *label, CFStringRef text) {
    SKSummaryRef s = SKSummaryCreateWithString(text);
    CFIndex ns = SKSummaryGetSentenceCount(s);
    long ro[32], is[32], ps[32];
    CFIndex got = SKSummaryGetSentenceSummaryInfo(s, ns, ro, is, ps);
    printf("%s: n=%ld got=%ld ranks(对齐is)=", label, (long)ns, (long)got);
    for (long i = 0; i < got; i++) printf("(s%ld:r%ld) ", is[i], ro[i]);
    printf("\n");
    CFRelease(s);
}

int main(void) {
    // 大小写: 折叠→s2垫底(rank3); 敏感→s2居首(rank1)
    ranks("CASE ", CFSTR("Zebra apple quokka. Wombat Apple jaguar. Salmon trout cod."));
    // 单字符: "I"计入→s0(10词)第1; 忽略→s0(9词)与s1平局, s1(靠后)第1
    ranks("1CHAR", CFSTR("I of the in on at by to we he. Zebra quokka aardvark tapir lemur wombat jaguar ocelot puma. Salmon trout cod bass tuna marlin herring."));
    return 0;
}
