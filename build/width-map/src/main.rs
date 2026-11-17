use unicode_width::{UnicodeWidthChar, UnicodeWidthStr};

fn main() {
    if let Some(path) = std::env::args().nth(1) {
        let source = std::fs::read_to_string(path).expect("read variation sequence data");
        let mut first = true;
        println!("[");
        for line in source.lines() {
            let value = line.split('#').next().unwrap_or("").trim();
            if value.is_empty() {
                continue;
            }
            let sequence = value.split(';').next().expect("sequence field");
            let codepoints: Vec<u32> = sequence.split_whitespace()
                .map(|part| u32::from_str_radix(part, 16).expect("Unicode code point"))
                .collect();
            let text: String = codepoints.iter().map(|code| char::from_u32(*code).expect("Unicode scalar")).collect();
            if !first {
                println!(",");
            }
            print!("[{},{},{}]", codepoints[0], codepoints[1], UnicodeWidthStr::width(text.as_str()));
            first = false;
        }
        println!("]");
        return;
    }
    let mut start = 0u32;
    let mut previous = -2i32;
    println!("{{\"crate\":\"unicode-width 0.2.2\",\"unicode\":\"17.0.0\",\"ranges\":[");
    let mut first = true;
    for code in 0..=0x110000u32 {
        let width = char::from_u32(code)
            .and_then(UnicodeWidthChar::width)
            .map(|value| value as i32)
            .unwrap_or(-1);
        if code == 0 {
            previous = width;
        } else if width != previous || code == 0x110000 {
            if !first {
                println!(",");
            }
            print!("[{start},{},{previous}]", code - 1);
            first = false;
            start = code;
            previous = width;
        }
    }
    println!("],\"samples\":[");
    for (index, text) in ["⏺", "⏺\u{fe0e}", "⏺\u{fe0f}", "Ǆ", "↜", "⏜", "가", "가", "ｱ", "⡿", "▐▛███▜▌"]
        .iter().enumerate()
    {
        if index != 0 {
            println!(",");
        }
        print!("[\"{text}\",{}]", UnicodeWidthStr::width(*text));
    }
    println!("]}}");
}
