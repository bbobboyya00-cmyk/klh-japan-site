---
slug: "spring-cloud-openfeign-declarative-client"
date: 2026-08-29T10:19:48+09:00
draft: false
image: ""
categories: ["Backend Architecture"]
author: "K-Life Hack"
title: "OpenFeign の 404 を呼び出し先とパスに分けて調べる"
description: "テスト用の受信側で、実際のメソッドとパスを記録します。ベース URL とメソッドの定義に同じ接頭辞が含まれると、想定とは別の URL が組み上がります。"
tags: ["Spring-Boot", "HTTP"]
lastmod: 2026-12-19T18:15:00+09:00
aliases: ["/tags/spring-cloud-openfeign/", "/tags/spring-cloud-openfeign/page/1/", "/tags/feignclient/", "/tags/feignclient/page/1/"]
---

テスト用の受信側で、実際のメソッドとパスを記録します。ベース URL とメソッドの定義に同じ接頭辞が含まれると、想定とは別の URL が組み上がります。

> 以下のログと数値は読み方を示す例です。環境ごとに出力は異なります。

## 依存関係と機能の有効化

OpenFeignを利用するには、ビルドスクリプトにスターター依存関係を追加し、アプリケーションのコンテキスト走査対象としてアノテーションを付与する必要があります。

### Gradle設定 (`build.gradle`)

```groovy
dependencies {
    implementation 'org.springframework.boot:spring-boot-starter-web'
    implementation 'org.springframework.cloud:spring-cloud-starter-openfeign'
    testImplementation 'org.springframework.boot:spring-boot-starter-test'
}
```

### ブートストラップクラスでの有効化

Springの起動クラスまたは設定クラスに `@EnableFeignClients` を付与し、実行時における動的プロキシの生成を指示します。

```java
package com.example.feign;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.cloud.openfeign.EnableFeignClients;

@EnableFeignClients
@SpringBootApplication
public class OpenFeignApplication {
    public static void main(String[] args) {
        SpringApplication.run(OpenFeignApplication.class, args);
    }
}
```

## モックエンドポイントとFeignクライアントの実装

通信の検証先となる標準的なRESTコントローラーと、それに対応する宣言的クライアントインターフェースを構築します。

### コントローラーの実装

```java
package com.example.feign;

import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RequestMapping("/test")
@RestController
public class TestController {

    @GetMapping
    public String test() {
        System.out.println("Hello, World!");
        return "Hello, World!";
    }
}
```

### FeignClient インターフェースの定義

```java
package com.example.feign;

import org.springframework.cloud.openfeign.FeignClient;
import org.springframework.web.bind.annotation.GetMapping;

@FeignClient(name = "test", url = "http://localhost:8080/test")
public interface TestClient {
    @GetMapping
    String test();
}
```

- <b>`name` 属性</b>: クライアントの識別名であり、サービスディスカバリ連携時のサービスIDとしても機能します。
- <b>`url` 属性</b>: 接続先の基底URLを指定します。明示的なURLが指定されている場合、ディスカバリクライアントによる名前解決をバイパスして直接HTTPリクエストが発行されます。

## 統合テストによる実行検証

Spring Bootの統合テスト環境を用いて、コンテキスト内でプロキシ生成された `TestClient` が実際にエンドポイントを呼び出し、期待通りのレスポンスを受信できるかを検証します。

```java
package com.example.feign;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;

import static org.assertj.core.api.Assertions.assertThat;

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.DEFINED_PORT)
class OpenFeignApplicationTests {

    @Autowired
    private TestClient testClient;

    @Test
    void contextLoads() {
        String result = testClient.test();
        assertThat(result).isEqualTo("Hello, World!");
    }
}
```

## 問題の切り分け

### 1. NoSuchBeanDefinitionException (クライアントBeanが見つからない)

`@EnableFeignClients` が配置されたパッケージと、`@FeignClient` インターフェースが配置されたパッケージが異なる場合、コンポーネントスキャン対象から漏れてコンテキスト初期化時にエラーが発生します。

```text
org.springframework.beans.factory.NoSuchBeanDefinitionException: No qualifying bean of type 'com.example.feign.TestClient' available
```

<b>対処法</b>: `@EnableFeignClients(basePackages = "com.example.feign")` のように明示的にスキャン基底パッケージを指定してください。

### 2. コネクションタイムアウトおよびリードタイムアウトの明示的制御

デフォルト設定ではネットワーク遅延や対象サービスのハング時にスレッドが長時間ブロックされる可能性があります。`application.yml` でクライアントごとのタイムアウト値を定義します。

```yaml
feign:
  client:
    config:
      default:
        connectTimeout: 5000
        readTimeout: 5000
        loggerLevel: full
```

## 出力例

ローカル環境で `./gradlew test` を実行した際のコンソールログおよびポート監視の出力例です。

```text
$ ./gradlew test

> Task :compileJava UP-TO-DATE
> Task :processResources UP-TO-DATE
> Task :classes UP-TO-DATE
> Task :compileTestJava UP-TO-DATE
> Task :processTestResources NO-SOURCE
> Task :testClasses UP-TO-DATE
> Task :test

2026-08-29T10:15:22.103+09:00  INFO 4120 --- [           main] c.e.feign.OpenFeignApplicationTests      : Starting OpenFeignApplicationTests using Java 17.0.12
2026-08-29T10:15:23.450+09:00  INFO 4120 --- [           main] o.s.b.w.embedded.tomcat.TomcatWebServer  : Tomcat started on port 8080 (http) with context path ''
Hello, World!
2026-08-29T10:15:24.112+09:00  INFO 4120 --- [           main] c.e.feign.OpenFeignApplicationTests      : Started OpenFeignApplicationTests in 2.215 seconds

BUILD SUCCESSFUL in 3s
3 actionable tasks: 1 executed, 2 up-to-date

```

```text
$ curl -i http://localhost:8080/test
HTTP/1.1 200
Content-Type: text/plain;charset=UTF-8
Content-Length: 13
Date: Sat, 29 Aug 2026 01:15:30 GMT

Hello, World!
```

## 関連資料

- [docs.spring.io · spring cloud openfeign](https://docs.spring.io/spring-cloud-openfeign/reference/spring-cloud-openfeign.html)
- [Kong に届くパスは /items と /api/items のどちらか](/p/ubuntu-nginx-kong-reverse-proxy/)
