---
title: "淘宝和天猫商品详情 API (V1)"
description: "获取淘宝和天猫商品详情数据，包括价格、图片和店铺详情，用于商品研究、目录监控和电商分析。"
---

# 淘宝和天猫商品详情 API (V1)

<ApiTester 
  method="GET" 
  path="/api/taobao/get-item-detail/v1" 
  summary="商品详情 (V1)" 
  openapiDefinitionUrl="https://docs.justoneapi.com/openapi/taobao-and-tmall/product-details-v1-zh.json" 
  :parameters='[{"name":"token","in":"query","description":"此 API 服务的访问令牌。","required":true,"schema":{"type":"string"}},{"name":"itemId","in":"query","description":"淘宝/天猫上的唯一商品标识符（商品ID）。","required":true,"schema":{"type":"string"}}]' 
  :requestBody='null'
/>

<ApiHealthSection api="/api/taobao/get-item-detail/v1" />

获取淘宝和天猫商品详情数据，包括价格、图片和店铺详情，用于商品研究、目录监控和电商分析。

## 使用提示

::: tip
此接口不支持部分商品。
:::

## 请求参数

<div class="api-doc-table api-doc-table--params">

| 参数名 | 位置 | 类型 | 必填 | 默认值 | 说明 |
| --- | --- | --- | --- | --- | --- |
| `token` | query | `string` | 是 | - | 此 API 服务的访问令牌。 |
| `itemId` | query | `string` | 是 | - | 淘宝/天猫上的唯一商品标识符（商品ID）。 |

</div>

## 代码示例

::: tip 💡 环境说明
默认请使用 `https://api.justoneapi.com`（`prod-global`）。是否需要切换环境，建议以真实接口调用的完整耗时为准；如果您在中国大陆地区发现 `prod-global` 完整响应时间较长，或实测 `prod-cn` 更快，可以将代码中的基地址切换为 `http://47.117.133.51:30015`（`prod-cn`）。
:::

::: code-group

```bash [🐚 cURL]
curl -X GET "https://api.justoneapi.com/api/taobao/get-item-detail/v1?token=YOUR_API_KEY&itemId=VALUE"
```

```text [🤖 AI 提示词]
我想使用 Just One API 提供的“商品详情 (V1)”接口。
接口地址: https://api.justoneapi.com/api/taobao/get-item-detail/v1
HTTP 方法: GET
身份验证: 在 URL 后添加查询参数“?token=您的API密钥”。
OpenAPI 定义: https://docs.justoneapi.com/openapi/taobao-and-tmall/product-details-v1-zh.json

请求参数说明:
- token (query): 此 API 服务的访问令牌。 (必填)
- itemId (query): 淘宝/天猫上的唯一商品标识符（商品ID）。 (必填)

返回格式: JSON

响应处理与错误码：
1. 需通过返回体中的 "code" 字段判断业务结果（code 为 0 表示成功）。
2. 超时建议：建议将请求超时时间设置为至少 60 秒。
3. 业务码说明：
   - 0: 成功
   - 100: Token 无效或已失效
   - 301: 采集失败，请重试
   - 302: 超出速率限制
   - 303: 超出每日配额
   - 400: 参数错误
   - 500: 内部服务器错误
   - 600: 权限不足
   - 601: 余额不足

请帮我用我擅长的编程语言写一个脚本来调用这个接口，并处理返回结果。
```

```python [🐍 Python]
import requests

url = "https://api.justoneapi.com/api/taobao/get-item-detail/v1?token=YOUR_API_KEY&itemId=VALUE"
response = requests.get(url)
print(response.json())
```

```js [🌐 JavaScript]
const response = await fetch("https://api.justoneapi.com/api/taobao/get-item-detail/v1?token=YOUR_API_KEY&itemId=VALUE", {
  method: "GET"
});
const data = await response.json();
console.log(data);
```

```java [☕ Java]
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;

public class Main {
    public static void main(String[] args) throws Exception {
        HttpClient client = HttpClient.newHttpClient();
        HttpRequest request = HttpRequest.newBuilder()
            .uri(URI.create("https://api.justoneapi.com/api/taobao/get-item-detail/v1?token=YOUR_API_KEY&itemId=VALUE"))
            .method("GET", HttpRequest.BodyPublishers.noBody())
            .build();

        HttpResponse<String> response = client.send(request, HttpResponse.BodyHandlers.ofString());
        System.out.println(response.body());
    }
}
```

```go [🐹 Go]
package main

import (
	"fmt"
	"io"
	"net/http"
)

func main() {
	client := &http.Client{}
	url := "https://api.justoneapi.com/api/taobao/get-item-detail/v1?token=YOUR_API_KEY&itemId=VALUE"
	req, _ := http.NewRequest("GET", url, nil)
	resp, _ := client.Do(req)
	defer resp.Body.Close()
	body, _ := io.ReadAll(resp.Body)
	fmt.Println(string(body))
}
```

```php [🐘 PHP]
<?php
$ch = curl_init();
curl_setopt($ch, CURLOPT_URL, "https://api.justoneapi.com/api/taobao/get-item-detail/v1?token=YOUR_API_KEY&itemId=VALUE");
curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
curl_setopt($ch, CURLOPT_CUSTOMREQUEST, "GET");
$response = curl_exec($ch);
curl_close($ch);
echo $response;
```

:::

<div style="text-align: right; margin-top: -20px; margin-bottom: 20px;">
<a href="/openapi/taobao-and-tmall/product-details-v1-zh.json" target="_blank" style="font-size: 12px; color: var(--vp-c-text-3); text-decoration: none; opacity: 0.8;">[OpenAPI 定义 (JSON)]</a>
</div>

## 响应结果示例

<ApiExampleSection api="/api/taobao/get-item-detail/v1" />
{
  "code": 0,
  "data": {
    "areaLimit": false,
    "coupon": {
      "coupon": {
        "couponInfo": "",
        "itemUrl": "https://s.click.taobao.com/t?e=m%3D2%26s%3DqyVH%2B0uKvp9w4vFB6t2Z2ueEDrYVVa64juWlisr3dOdyINtkUhsv0HkMirKDepN%2BK7PhFmWInHYisfKzO8so1xu6na8EXhhnAaBgo8F%2B%2BfGrSFDTfU7vT1EfMORkUP3MUyNpxLfgKr0jWpzpm6nEC2nFn6x4rTe8r4xtRTCErO%2B8fSlN%2BTCy2GNFXBolPiYqbN%2B2tZ9%2FVZtbyb8N54t2mvjIbWkxBDEJc0yb3hcvmupghAstPOaGjqId9snoJjINcSpj5qSCmbA%3D&union_lens=lensId%3AOPT%401778209203%40213d6c51_0d16_19e05872515_c42c%4001%40eyJmbG9vcklkIjo3MjU3OH0ie"
      }
    },
    "freeShipping": false,
    "item": {
      "categoryId": "50012582",
      "images": [
        "//img.alicdn.com/imgextra/i1/1782885107/O1CN01q7NO8S1nb3JfVpcQP_!!1782885107.jpg",
        "//img.alicdn.com/imgextra/i3/1782885107/O1CN01dGuVsE1nb3Jq7SkkG_!!1782885107.jpg",
        "//img.alicdn.com/imgextra/i1/1782885107/O1CN01kqmAbB1nb3JeYxi9Y_!!1782885107.jpg",
        "//img.alicdn.com/imgextra/i3/1782885107/O1CN01u1MNC01nb3JrmRIAq_!!1782885107.jpg",
        "//img.alicdn.com/imgextra/i2/1782885107/O1CN01EJ4q0C1nb3Jj9YlRS_!!1782885107.jpg"
      ],
      "itemId": 620210933491,
      "location": "北京",
      "rootCategoryId": "50008090",
      "sellCount": "100+",
      "seoItemType": "taobao",
      "title": "笔电包16寸14男女适用苹果联想华为背包双肩包拯救者y9000p",
      "videos": [
        {
          "coverUrl": "https://img.alicdn.com/imgextra/i2/1782885107/O1CN01D4KePQ1nb3L7KbzqH_!!1782885107-0-tbvideo.jpg",
          "uploadDate": "20250822 12:11:10",
          "videoUrl": "https://cloud.video.taobao.com/play/u/1782885107/p/2/e/6/t/1/283662117088.mp4?appKey=38829"
        }
      ]
    },
    "itemAskDOList": [
      {
        "answerList": [
          {
            "answerContent": "好看，也很值得买。我买给我老公，非常好看。",
            "createTime": "2025-05-07 19:39:55",
            "userNick": "t***8"
          },
          {
            "answerContent": "挺好看的",
            "createTime": "2025-05-07 19:59:12",
            "userNick": "默***4"
          },
          {
            "answerContent": "好是好看，但容量不大，建议买大号的",
            "createTime": "2025-05-07 22:01:27",
            "userNick": "g***9"
          },
          {
            "answerContent": "就是全黑的，方方正正的",
            "createTime": "2025-05-07 18:51:18",
            "userNick": "t***1"
          },
          {
            "answerContent": "好看",
            "createTime": "2025-05-07 19:28:55",
            "userNick": "s***g"
          }
        ],
        "askContent": "好看吗？",
        "askUserNick": "t***1",
        "createTime": "2025-05-07 18:49:44"
      },
      {
        "answerList": [
          {
            "answerContent": "我感觉不错",
            "createTime": "2025-04-06 19:53:38",
            "userNick": "花***辰"
          },
          {
            "answerContent": "还行",
            "createTime": "2025-04-05 06:12:28",
            "userNick": "y***y"
          }
        ],
        "askContent": "质量好吗",
        "askUserNick": "t***6",
        "createTime": "2025-04-05 00:20:49"
      },
      {
        "answerList": [
          {
            "answerContent": "应该还行，但我不大用，太厚了点",
            "createTime": "2024-12-08 18:41:22",
            "userNick": "m***畏"
          },
          {
            "answerContent": "给老公买的，平常就是放车里，这玩意就和书包似的，不磨不蹭应该都没问题，",
            "createTime": "2024-12-07 12:11:23",
            "userNick": "t***7"
          },
          {
            "answerContent": "蛮好的",
            "createTime": "2024-12-07 09:00:49",
            "userNick": "h***8"
          },
          {
            "answerContent": "可以呀",
            "createTime": "2024-12-05 20:14:21",
            "userNick": "安***3"
          },
          {
            "answerContent": "可以",
            "createTime": "2024-12-05 20:00:49",
            "userNick": "思***9"
          }
        ],
        "askContent": "材质耐用吗？",
        "askUserNick": "y***n",
        "createTime": "2024-12-05 19:55:58"
      },
      {
        "answerList": [
          {
            "answerContent": "键盘不行",
            "createTime": "2024-11-07 18:42:56",
            "userNick": "没***9"
          },
          {
            "answerContent": "能装下",
            "createTime": "2024-11-02 17:42:34",
            "userNick": "t***6"
          },
          {
            "answerContent": "能放的下，不过不要相信充电，需自备移动充",
            "createTime": "2024-10-31 13:13:17",
            "userNick": "w***9"
          },
          {
            "answerContent": "不知道，应该不行吧，我买的大的",
            "createTime": "2024-10-31 09:36:02",
            "userNick": "t***7"
          }
        ],
        "askContent": "16寸游戏本加充电器和键盘，15.6寸的包能装得下吗",
        "askUserNick": "t***8",
        "createTime": "2024-10-31 00:54:45"
      },
      {
        "answerList": [
          {
            "answerContent": "不错，正在使用",
            "createTime": "2024-09-20 12:25:31",
            "userNick": "x***8"
          },
          {
            "answerContent": "没有，挺厚实的",
            "createTime": "2024-09-19 19:39:08",
            "userNick": "t***8"
          },
          {
            "answerContent": "还行吧，没什么异味",
            "createTime": "2024-09-19 13:45:09",
            "userNick": "l***u"
          },
          {
            "answerContent": "没有",
            "createTime": "2024-09-18 16:26:12",
            "userNick": "t***5"
          },
          {
            "answerContent": "没有异味 质量不错",
            "createTime": "2024-09-18 16:09:16",
            "userNick": "t***2"
          }
        ],
        "askContent": "这个材质怎么样？有异味吗？",
        "askUserNick": "t***6",
        "createTime": "2024-09-18 15:55:36"
      },
      {
        "answerList": [
          {
            "answerContent": "这种型号问客服就好了",
            "createTime": "2024-08-16 18:02:00",
            "userNick": "走***买"
          },
          {
            "answerContent": "不能",
            "createTime": "2024-08-14 10:54:36",
            "userNick": "小***3"
          },
          {
            "answerContent": "侧着放可以",
            "createTime": "2024-08-13 23:35:20",
            "userNick": "t***9"
          },
          {
            "answerContent": "应该可以吧，没有16寸电脑，你看下袋子尺寸，对比电脑尺寸啊",
            "createTime": "2024-11-07 05:19:48",
            "userNick": "m***畏"
          }
        ],
        "askContent": "14寸能放得下16寸的电脑吗？",
        "askUserNick": "t***2",
        "createTime": "2024-08-13 12:42:26"
      },
      {
        "answerList": [
          {
            "answerContent": "没称过",
            "createTime": "2024-08-06 14:47:08",
            "userNick": "z***1"
          },
          {
            "answerContent": "这谁会去专门称",
            "createTime": "2024-08-06 13:19:21",
            "userNick": "刘***朝"
          },
          {
            "answerContent": "问卖家",
            "createTime": "2024-08-07 10:00:32",
            "userNick": "至***堂"
          },
          {
            "answerContent": "1斤左右吧，不重",
            "createTime": "2024-08-08 23:38:10",
            "userNick": "l***o"
          },
          {
            "answerContent": "不轻",
            "createTime": "2024-10-31 13:15:26",
            "userNick": "w***9"
          },
          {
            "answerContent": "没称过  不过还可以",
            "createTime": "2024-08-06 22:14:56",
            "userNick": "1***s"
          },
          {
            "answerContent": "问卖家",
            "createTime": "2024-08-06 13:03:13",
            "userNick": "至***堂"
          },
          {
            "answerContent": "不知道，没称，反正不是很重，能接受",
            "createTime": "2024-08-07 08:42:14",
            "userNick": "t***0"
          }
        ],
        "askContent": "请问下，空包重量有多少",
        "askUserNick": "j***2",
        "createTime": "2024-08-06 08:59:48"
      },
      {
        "answerList": [
          {
            "answerContent": "可以",
            "createTime": "2024-07-20 10:06:26",
            "userNick": "英***3"
          },
          {
            "answerContent": "不知道你的型号，我的是y7000p",
            "createTime": "2024-07-06 12:03:11",
            "userNick": "泊***园"
          },
          {
            "answerContent": "买的时候咨询过客服，16英寸游戏本推荐买这个，不清楚的话可以问下客服",
            "createTime": "2024-07-04 21:54:29",
            "userNick": "一***y"
          },
          {
            "answerContent": "不清楚",
            "createTime": "2024-07-03 09:16:40",
            "userNick": "m***8"
          }
        ],
        "askContent": "拯救者y9000p+充电器+柯芝k75+G502能装得下嘛？",
        "askUserNick": "t***3",
        "createTime": "2024-07-02 15:22:03"
      },
      {
        "answerList": [
          {
            "answerContent": "挺结实的",
            "createTime": "2024-08-15 17:22:08",
            "userNick": "幻***柒"
          },
          {
            "answerContent": "没问题",
            "createTime": "2024-06-03 22:41:44",
            "userNick": "l***i"
          },
          {
            "answerContent": "暂时没有坏，才背过几次呢",
            "createTime": "2024-06-03 15:00:11",
            "userNick": "临***影"
          },
          {
            "answerContent": "质量很好，不会",
            "createTime": "2024-06-03 14:52:50",
            "userNick": "国***夏"
          },
          {
            "answerContent": "不容易",
            "createTime": "2024-06-03 14:16:19",
            "userNick": "t***0"
          },
          {
            "answerContent": "不容易，很结实",
            "createTime": "2024-06-03 13:46:54",
            "userNick": "t***3"
          }
        ],
        "askContent": "背包带容易坏吗",
        "askUserNick": "t***4",
        "createTime": "2024-06-03 12:20:57"
      },
      {
        "answerList": [
          {
            "answerContent": "非常结实",
            "createTime": "2024-05-17 14:14:23",
            "userNick": "蕾***5"
          },
          {
            "answerContent": "包还是比较结实，不过打开味道很大，很刺鼻，太阳下晒了一星期，又在通风处放了几天才好点，一个月后才没有什么味道",
            "createTime": "2024-05-17 20:19:43",
            "userNick": "h***g"
          },
          {
            "answerContent": "结突",
            "createTime": "2024-05-18 13:58:46",
            "userNick": "熊***艳"
          },
          {
            "answerContent": "还行",
            "createTime": "2024-05-16 00:31:00",
            "userNick": "v***8"
          },
          {
            "answerContent": "结实",
            "createTime": "2024-05-16 07:09:38",
            "userNick": "t***1"
          },
          {
            "answerContent": "很结实的",
            "createTime": "2024-05-16 16:33:29",
            "userNick": "罗***1"
          },
          {
            "answerContent": "不错的",
            "createTime": "2024-05-16 09:19:16",
            "userNick": "5***b"
          },
          {
            "answerContent": "还可以",
            "createTime": "2024-05-17 13:40:04",
            "userNick": "c***6"
          },
          {
            "answerContent": "非常好结实",
            "createTime": "2024-05-17 14:13:20",
            "userNick": "蕾***5"
          }
        ],
        "askContent": "包结实吗",
        "askUserNick": "t***0",
        "createTime": "2024-05-15 23:18:02"
      }
    ],
    "itemExist": true,
    "itemPrice": {
      "endTime": "2030-02-01 23:59:59",
      "exchangePriceHKD": "69.60",
      "exchangePriceTWD": "278.85",
      "hasRangePrice": true,
      "originalPrice": "399.90",
      "price": "59.90-94.90",
      "promotionName": "热卖促销",
      "promotionPrice": "59.90",
      "remark": "价格可能因优惠活动发生变化",
      "startTime": "2025-01-02 00:00:00"
    },
    "itemSkuDO": {
      "skuList": {
        "5118732576584": {
          "quantity": "0",
          "price": "399.90",
          "propPath": "21433:27579886;1627207:8619020416",
          "skuId": 5118732576584,
          "priceMoney": 39990
        },
        "5118732576585": {
          "quantity": "0",
          "price": "399.90",
          "propPath": "21433:27579886;1627207:8633276843",
          "skuId": 5118732576585,
          "priceMoney": 39990
        },
        "5118732576586": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:27579886;1627207:8850085755",
          "skuId": 5118732576586,
          "priceMoney": 39990
        },
        "5118732576587": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:27579886;1627207:8850085757",
          "skuId": 5118732576587,
          "priceMoney": 39990
        },
        "5118732576588": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:27579886;1627207:8850085759",
          "skuId": 5118732576588,
          "priceMoney": 39990
        },
        "4553346542936": {
          "quantity": "0",
          "price": "399.90",
          "propPath": "21433:21373;1627207:8589160358",
          "skuId": 4553346542936,
          "priceMoney": 39990
        },
        "5118732576580": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:27579886;1627207:24812942323",
          "skuId": 5118732576580,
          "priceMoney": 39990
        },
        "5118732576581": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:27579886;1627207:27835797781",
          "skuId": 5118732576581,
          "priceMoney": 39990
        },
        "5118732576582": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:27579886;1627207:27835797782",
          "skuId": 5118732576582,
          "priceMoney": 39990
        },
        "5118732576583": {
          "quantity": "0",
          "price": "399.90",
          "propPath": "21433:27579886;1627207:8589160358",
          "skuId": 5118732576583,
          "priceMoney": 39990
        },
        "5118732576553": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:12563493;1627207:16432173769",
          "skuId": 5118732576553,
          "priceMoney": 39990
        },
        "5118732576554": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:12563493;1627207:17229206981",
          "skuId": 5118732576554,
          "priceMoney": 39990
        },
        "4711093883812": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:21373;1627207:27835797781",
          "skuId": 4711093883812,
          "priceMoney": 39990
        },
        "5118732576555": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:12563493;1627207:17229206982",
          "skuId": 5118732576555,
          "priceMoney": 39990
        },
        "5118732576556": {
          "quantity": "0",
          "price": "399.90",
          "propPath": "21433:12563493;1627207:23023534496",
          "skuId": 5118732576556,
          "priceMoney": 39990
        },
        "5118732576557": {
          "quantity": "0",
          "price": "399.90",
          "propPath": "21433:12563493;1627207:23023534497",
          "skuId": 5118732576557,
          "priceMoney": 39990
        },
        "5118732576558": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:12563493;1627207:23029090964",
          "skuId": 5118732576558,
          "priceMoney": 39990
        },
        "5118732576559": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:12563493;1627207:23029168451",
          "skuId": 5118732576559,
          "priceMoney": 39990
        },
        "4556854559028": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:21373;1627207:8850085755",
          "skuId": 4556854559028,
          "priceMoney": 39990
        },
        "5118732576562": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:12563493;1627207:24812942323",
          "skuId": 5118732576562,
          "priceMoney": 39990
        },
        "4556854559034": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:21373;1627207:8850085759",
          "skuId": 4556854559034,
          "priceMoney": 39990
        },
        "5118732576563": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:12563493;1627207:27835797781",
          "skuId": 5118732576563,
          "priceMoney": 39990
        },
        "5118732576564": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:12563493;1627207:27835797782",
          "skuId": 5118732576564,
          "priceMoney": 39990
        },
        "5118732576565": {
          "quantity": "0",
          "price": "399.90",
          "propPath": "21433:12563493;1627207:8589160358",
          "skuId": 5118732576565,
          "priceMoney": 39990
        },
        "5118732576566": {
          "quantity": "0",
          "price": "399.90",
          "propPath": "21433:12563493;1627207:8619020416",
          "skuId": 5118732576566,
          "priceMoney": 39990
        },
        "5118732576567": {
          "quantity": "0",
          "price": "399.90",
          "propPath": "21433:12563493;1627207:8633276843",
          "skuId": 5118732576567,
          "priceMoney": 39990
        },
        "5118732576568": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:12563493;1627207:8850085755",
          "skuId": 5118732576568,
          "priceMoney": 39990
        },
        "4556854559031": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:21373;1627207:8850085757",
          "skuId": 4556854559031,
          "priceMoney": 39990
        },
        "5118732576569": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:12563493;1627207:8850085757",
          "skuId": 5118732576569,
          "priceMoney": 39990
        },
        "5095300330629": {
          "quantity": "0",
          "price": "399.90",
          "propPath": "21433:21373;1627207:23023534496",
          "skuId": 5095300330629,
          "priceMoney": 39990
        },
        "5265461184535": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:27579886;1627207:30516862768",
          "skuId": 5265461184535,
          "priceMoney": 39990
        },
        "5265461184534": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:27579886;1627207:30516862767",
          "skuId": 5265461184534,
          "priceMoney": 39990
        },
        "4556854559037": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:21373;1627207:17229206981",
          "skuId": 4556854559037,
          "priceMoney": 39990
        },
        "5265461184533": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:21373;1627207:30516862768",
          "skuId": 5265461184533,
          "priceMoney": 39990
        },
        "5265461184532": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:21373;1627207:30516862767",
          "skuId": 5265461184532,
          "priceMoney": 39990
        },
        "5118732576560": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:12563493;1627207:23029168452",
          "skuId": 5118732576560,
          "priceMoney": 39990
        },
        "5265461184531": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:12563493;1627207:30516862768",
          "skuId": 5265461184531,
          "priceMoney": 39990
        },
        "5118732576561": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:12563493;1627207:24812942322",
          "skuId": 5118732576561,
          "priceMoney": 39990
        },
        "5265461184530": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:12563493;1627207:30516862767",
          "skuId": 5265461184530,
          "priceMoney": 39990
        },
        "5118732576573": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:27579886;1627207:17229206982",
          "skuId": 5118732576573,
          "priceMoney": 39990
        },
        "5118732576574": {
          "quantity": "0",
          "price": "399.90",
          "propPath": "21433:27579886;1627207:23023534496",
          "skuId": 5118732576574,
          "priceMoney": 39990
        },
        "5118732576575": {
          "quantity": "0",
          "price": "399.90",
          "propPath": "21433:27579886;1627207:23023534497",
          "skuId": 5118732576575,
          "priceMoney": 39990
        },
        "5118732576576": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:27579886;1627207:23029090964",
          "skuId": 5118732576576,
          "priceMoney": 39990
        },
        "5008907144953": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:21373;1627207:24812942322",
          "skuId": 5008907144953,
          "priceMoney": 39990
        },
        "4556854559040": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:21373;1627207:17229206982",
          "skuId": 4556854559040,
          "priceMoney": 39990
        },
        "5118732576577": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:27579886;1627207:23029168451",
          "skuId": 5118732576577,
          "priceMoney": 39990
        },
        "4922485608344": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:21373;1627207:23029168452",
          "skuId": 4922485608344,
          "priceMoney": 39990
        },
        "5008907144954": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:21373;1627207:24812942323",
          "skuId": 5008907144954,
          "priceMoney": 39990
        },
        "5118732576578": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:27579886;1627207:23029168452",
          "skuId": 5118732576578,
          "priceMoney": 39990
        },
        "5288359466201": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:21373;1627207:27835797782",
          "skuId": 5288359466201,
          "priceMoney": 39990
        },
        "4922485608346": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:21373;1627207:23029090964",
          "skuId": 4922485608346,
          "priceMoney": 39990
        },
        "5118732576579": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:27579886;1627207:24812942322",
          "skuId": 5118732576579,
          "priceMoney": 39990
        },
        "4922485608345": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:21373;1627207:23029168451",
          "skuId": 4922485608345,
          "priceMoney": 39990
        },
        "4556854559043": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:21373;1627207:16432173769",
          "skuId": 4556854559043,
          "priceMoney": 39990
        },
        "4553346542937": {
          "quantity": "0",
          "price": "399.90",
          "propPath": "21433:21373;1627207:23023534497",
          "skuId": 4553346542937,
          "priceMoney": 39990
        },
        "4553346542938": {
          "quantity": "0",
          "price": "399.90",
          "propPath": "21433:21373;1627207:8619020416",
          "skuId": 4553346542938,
          "priceMoney": 39990
        },
        "4566126646849": {
          "quantity": "0",
          "price": "399.90",
          "propPath": "21433:21373;1627207:8633276843",
          "skuId": 4566126646849,
          "priceMoney": 39990
        },
        "5118732576570": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:12563493;1627207:8850085759",
          "skuId": 5118732576570,
          "priceMoney": 39990
        },
        "5118732576571": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:27579886;1627207:16432173769",
          "skuId": 5118732576571,
          "priceMoney": 39990
        },
        "5118732576572": {
          "quantity": "200",
          "price": "399.90",
          "propPath": "21433:27579886;1627207:17229206981",
          "skuId": 5118732576572,
          "priceMoney": 39990
        }
      },
      "skuPVPairList": [
        {
          "propPath": "21433:21373;1627207:23023534496",
          "skuId": 5095300330629
        },
        {
          "propPath": "21433:12563493;1627207:23023534496",
          "skuId": 5118732576556
        },
        {
          "propPath": "21433:27579886;1627207:23023534496",
          "skuId": 5118732576574
        },
        {
          "propPath": "21433:21373;1627207:8850085755",
          "skuId": 4556854559028
        },
        {
          "propPath": "21433:12563493;1627207:8850085755",
          "skuId": 5118732576568
        },
        {
          "propPath": "21433:27579886;1627207:8850085755",
          "skuId": 5118732576586
        },
        {
          "propPath": "21433:21373;1627207:17229206981",
          "skuId": 4556854559037
        },
        {
          "propPath": "21433:12563493;1627207:17229206981",
          "skuId": 5118732576554
        },
        {
          "propPath": "21433:27579886;1627207:17229206981",
          "skuId": 5118732576572
        },
        {
          "propPath": "21433:21373;1627207:23029090964",
          "skuId": 4922485608346
        },
        {
          "propPath": "21433:12563493;1627207:23029090964",
          "skuId": 5118732576558
        },
        {
          "propPath": "21433:27579886;1627207:23029090964",
          "skuId": 5118732576576
        },
        {
          "propPath": "21433:21373;1627207:8850085757",
          "skuId": 4556854559031
        },
        {
          "propPath": "21433:12563493;1627207:8850085757",
          "skuId": 5118732576569
        },
        {
          "propPath": "21433:27579886;1627207:8850085757",
          "skuId": 5118732576587
        },
        {
          "propPath": "21433:21373;1627207:17229206982",
          "skuId": 4556854559040
        },
        {
          "propPath": "21433:12563493;1627207:17229206982",
          "skuId": 5118732576555
        },
        {
          "propPath": "21433:27579886;1627207:17229206982",
          "skuId": 5118732576573
        },
        {
          "propPath": "21433:21373;1627207:23029168451",
          "skuId": 4922485608345
        },
        {
          "propPath": "21433:12563493;1627207:23029168451",
          "skuId": 5118732576559
        },
        {
          "propPath": "21433:27579886;1627207:23029168451",
          "skuId": 5118732576577
        },
        {
          "propPath": "21433:21373;1627207:8850085759",
          "skuId": 4556854559034
        },
        {
          "propPath": "21433:12563493;1627207:8850085759",
          "skuId": 5118732576570
        },
        {
          "propPath": "21433:27579886;1627207:8850085759",
          "skuId": 5118732576588
        },
        {
          "propPath": "21433:21373;1627207:16432173769",
          "skuId": 4556854559043
        },
        {
          "propPath": "21433:12563493;1627207:16432173769",
          "skuId": 5118732576553
        },
        {
          "propPath": "21433:27579886;1627207:16432173769",
          "skuId": 5118732576571
        },
        {
          "propPath": "21433:21373;1627207:23029168452",
          "skuId": 4922485608344
        },
        {
          "propPath": "21433:12563493;1627207:23029168452",
          "skuId": 5118732576560
        },
        {
          "propPath": "21433:27579886;1627207:23029168452",
          "skuId": 5118732576578
        },
        {
          "propPath": "21433:21373;1627207:24812942322",
          "skuId": 5008907144953
        },
        {
          "propPath": "21433:12563493;1627207:24812942322",
          "skuId": 5118732576561
        },
        {
          "propPath": "21433:27579886;1627207:24812942322",
          "skuId": 5118732576579
        },
        {
          "propPath": "21433:21373;1627207:24812942323",
          "skuId": 5008907144954
        },
        {
          "propPath": "21433:12563493;1627207:24812942323",
          "skuId": 5118732576562
        },
        {
          "propPath": "21433:27579886;1627207:24812942323",
          "skuId": 5118732576580
        },
        {
          "propPath": "21433:21373;1627207:30516862767",
          "skuId": 5265461184532
        },
        {
          "propPath": "21433:12563493;1627207:30516862767",
          "skuId": 5265461184530
        },
        {
          "propPath": "21433:27579886;1627207:30516862767",
          "skuId": 5265461184534
        },
        {
          "propPath": "21433:21373;1627207:27835797781",
          "skuId": 4711093883812
        },
        {
          "propPath": "21433:12563493;1627207:27835797781",
          "skuId": 5118732576563
        },
        {
          "propPath": "21433:27579886;1627207:27835797781",
          "skuId": 5118732576581
        },
        {
          "propPath": "21433:21373;1627207:27835797782",
          "skuId": 5288359466201
        },
        {
          "propPath": "21433:12563493;1627207:27835797782",
          "skuId": 5118732576564
        },
        {
          "propPath": "21433:27579886;1627207:27835797782",
          "skuId": 5118732576582
        },
        {
          "propPath": "21433:21373;1627207:30516862768",
          "skuId": 5265461184533
        },
        {
          "propPath": "21433:12563493;1627207:30516862768",
          "skuId": 5265461184531
        },
        {
          "propPath": "21433:27579886;1627207:30516862768",
          "skuId": 5265461184535
        },
        {
          "propPath": "21433:21373;1627207:8633276843",
          "skuId": 4566126646849
        },
        {
          "propPath": "21433:12563493;1627207:8633276843",
          "skuId": 5118732576567
        },
        {
          "propPath": "21433:27579886;1627207:8633276843",
          "skuId": 5118732576585
        },
        {
          "propPath": "21433:21373;1627207:23023534497",
          "skuId": 4553346542937
        },
        {
          "propPath": "21433:12563493;1627207:23023534497",
          "skuId": 5118732576557
        },
        {
          "propPath": "21433:27579886;1627207:23023534497",
          "skuId": 5118732576575
        },
        {
          "propPath": "21433:21373;1627207:8589160358",
          "skuId": 4553346542936
        },
        {
          "propPath": "21433:12563493;1627207:8589160358",
          "skuId": 5118732576565
        },
        {
          "propPath": "21433:27579886;1627207:8589160358",
          "skuId": 5118732576583
        },
        {
          "propPath": "21433:21373;1627207:8619020416",
          "skuId": 4553346542938
        },
        {
          "propPath": "21433:12563493;1627207:8619020416",
          "skuId": 5118732576566
        },
        {
          "propPath": "21433:27579886;1627207:8619020416",
          "skuId": 5118732576584
        }
      ],
      "skuPropertyList": [
        {
          "name": "尺寸",
          "pid": 21433,
          "propertyValues": [
            {
              "name": "14寸",
              "vid": 21373
            },
            {
              "name": "15.6寸",
              "vid": 12563493
            },
            {
              "name": "17.3寸",
              "vid": 27579886
            }
          ]
        },
        {
          "name": "颜色分类",
          "pid": 1627207,
          "propertyValues": [
            {
              "image": "https://img.alicdn.com/imgextra/i2/1782885107/O1CN01vikO281nb3VQpnrXS_!!1782885107.png",
              "name": "【各版本区别说明】",
              "vid": 23023534496
            },
            {
              "image": "https://img.alicdn.com/imgextra/i2/1782885107/O1CN01A3PXgv1nb3KvgweUE_!!1782885107.jpg",
              "name": "深空灰—四大隔层【标准版】",
              "vid": 8850085755
            },
            {
              "image": "https://img.alicdn.com/imgextra/i3/1782885107/O1CN01VijZ6c1nb3JfyOd2U_!!1782885107.jpg",
              "name": "深空灰—四大隔层【升级版】",
              "vid": 17229206981
            },
            {
              "image": "https://img.alicdn.com/imgextra/i3/1782885107/O1CN01EDt8AM1nb3VIv7x9C_!!1782885107.jpg",
              "name": "深空灰-四大隔层【旗舰版 -全新升级】",
              "vid": 23029090964
            },
            {
              "image": "https://img.alicdn.com/imgextra/i1/1782885107/O1CN01Ywnmsy1nb3KyYM23h_!!1782885107.jpg",
              "name": "星光灰—四大隔层【标准版】",
              "vid": 8850085757
            },
            {
              "image": "https://img.alicdn.com/imgextra/i4/1782885107/O1CN014LK3dM1nb3JfYMaAg_!!1782885107.jpg",
              "name": "星光灰—四大隔层【升级版】",
              "vid": 17229206982
            },
            {
              "image": "https://img.alicdn.com/imgextra/i3/1782885107/O1CN01x3BgiT1nb3VHYRhjP_!!1782885107.jpg",
              "name": "星光灰-四大隔层【旗舰版 -全新升级】",
              "vid": 23029168451
            },
            {
              "image": "https://img.alicdn.com/imgextra/i2/1782885107/O1CN01IW4amF1nb3L1Zkvte_!!1782885107.jpg",
              "name": "曜石黑—四大隔层【标准版】",
              "vid": 8850085759
            },
            {
              "image": "https://img.alicdn.com/imgextra/i3/1782885107/O1CN01Wi6t4C1nb3JfYOOQ4_!!1782885107.jpg",
              "name": "曜石黑—四大隔层【升级版】",
              "vid": 16432173769
            },
            {
              "image": "https://img.alicdn.com/imgextra/i2/1782885107/O1CN019DlXWd1nb3VM0DMo5_!!1782885107.jpg",
              "name": "曜石黑-四大隔层【旗舰版 -全新升级】",
              "vid": 23029168452
            },
            {
              "image": "https://img.alicdn.com/imgextra/i2/1782885107/O1CN01SChQ341nb3Xysx5ey_!!1782885107.jpg",
              "name": "米白色—四大隔层【标准版】",
              "vid": 24812942322
            },
            {
              "image": "https://img.alicdn.com/imgextra/i1/1782885107/O1CN01igB6Lq1nb3XysiWZ3_!!1782885107.jpg",
              "name": "米白色—四大隔层【升级版】",
              "vid": 24812942323
            },
            {
              "image": "https://img.alicdn.com/imgextra/i4/1782885107/O1CN01DngG4Q1nb3dBaLLrH_!!1782885107.jpg",
              "name": "米白色—四大隔层【旗舰版】",
              "vid": 30516862767
            },
            {
              "image": "https://img.alicdn.com/imgextra/i3/1782885107/O1CN015f6oyc1nb3M0VU2oy_!!1782885107.jpg",
              "name": "香芋紫—四大隔层【标准版上新颜色】",
              "vid": 27835797781
            },
            {
              "image": "https://img.alicdn.com/imgextra/i2/1782885107/O1CN01lHM9TF1nb3akFeUxx_!!1782885107.png",
              "name": "香芋紫—四大隔层【升级版上新颜色】",
              "vid": 27835797782
            },
            {
              "image": "https://img.alicdn.com/imgextra/i1/1782885107/O1CN014OQoDm1nb3dEYBzC2_!!1782885107.jpg",
              "name": "香芋紫—四大隔层【旗舰版上新颜色】",
              "vid": 30516862768
            },
            {
              "name": "————— 本商品包含以下服务 —————",
              "vid": 8633276843
            },
            {
              "image": "https://img.alicdn.com/imgextra/i4/1782885107/O1CN018Nri8o1nb3JUUcXAO_!!1782885107.jpg",
              "name": "【质保一年 质量问题直接换新】",
              "vid": 23023534497
            },
            {
              "image": "https://img.alicdn.com/imgextra/i3/1782885107/O1CN01f69ftB1nb3JVTQCRQ_!!1782885107.jpg",
              "name": "【送运费险 免费试用 想退就退】",
              "vid": 8589160358
            },
            {
              "image": "https://img.alicdn.com/imgextra/i3/1782885107/O1CN010DfHuQ1nb3JLFA01N_!!1782885107.jpg",
              "name": "【急速发货 当天付款 当天发货】",
              "vid": 8619020416
            }
          ]
        }
      ]
    },
    "itemTrade": {
      "paymentList": [
        {
          "logo": "//img.alicdn.com/tfs/TB1XeDvQFXXXXc5XXXXXXXXXXXX-32-32.png",
          "name": "蚂蚁花呗"
        },
        {
          "logo": "//img.alicdn.com/tfs/TB1FdDlQFXXXXa5XpXXXXXXXXXX-32-32.png",
          "name": "集分宝"
        },
        {
          "name": "支付宝支付"
        }
      ],
      "soldQuantityTotal": "100+"
    },
    "merchantReturnRegion": [
      "HK",
      "TW"
    ],
    "props": {
      "groupProps": [
        {
          "基本信息": [
            {
              "品牌": "其他家"
            },
            {
              "型号": "8001233"
            },
            {
              "风格": "简约"
            },
            {
              "款式": "双肩"
            },
            {
              "材质": "聚酯纤维"
            },
            {
              "尺寸": "14寸,15.6寸,17.3寸"
            },
            {
              "颜色分类": "【各版本区别说明】,深空灰—四大隔层【标准版】,深空灰—四大隔层【升级版】,深空灰-四大隔层【旗舰版,星光灰—四大隔层【标准版】,星光灰—四大隔层【升级版】,星光灰-四大隔层【旗舰版,曜石黑—四大隔层【标准版】,曜石黑—四大隔层【升级版】,曜石黑-四大隔层【旗舰版,米白色—四大隔层【标准版】,米白色—四大隔层【升级版】,米白色—四大隔层【旗舰版】,香芋紫—四大隔层【标准版上新颜色】,香芋紫—四大隔层【升级版上新颜色】,香芋紫—四大隔层【旗舰版上新颜色】,————— 本商品包含以下服务,【质保一年 质量问题直接换新】,【送运费险 免费试用 想退就退】,【急速发货 当天付款 当天发货】"
            }
          ]
        }
      ]
    },
    "rate": {
      "badCount": "0",
      "badPercent": "0%",
      "goodCount": "800+",
      "goodPercent": "99%",
      "hasAppendCount": "0",
      "hasMediaCount": "3",
      "hasNextPage": true,
      "neutralPercent": "1%",
      "rateList": [
        {
          "commentScore": "5",
          "content": "之前老款用了三年，因为喜欢这个包的设计，性价比又高买了这款包的新款，另外有个建议希望能保留老款包下面的小袋子，放证件钥匙等物品会方便一些",
          "dateTime": "2026.04.20 22:33",
          "headPic": "https://gw.alicdn.com/imgextra/i3/O1CN01YXMxVW1ng5k8sZ6L3_!!6000000005118-0-tps-160-160.jpg_Q75.jpg_.webp",
          "images": [
            "//img.alicdn.com/imgextra/i4/4611686018427386373/O1CN01kLWWMW1zu5gm8HO9N_!!4611686018427386373-0-rate.jpg",
            "//img.alicdn.com/imgextra/i1/4611686018427386373/O1CN01tE8ybA1zu5glzVJiD_!!4611686018427386373-0-rate.jpg"
          ],
          "likeCount": 0,
          "skuInfo": "尺寸:17.3寸;颜色分类:曜石黑-四大隔层【旗舰版[-全新升级】]",
          "userName": "t***5"
        },
        {
          "commentScore": "5",
          "content": "收到货觉得外观真的很漂亮",
          "dateTime": "2026.04.20 17:37",
          "headPic": "https://gw.alicdn.com/imgextra/i3/O1CN01YXMxVW1ng5k8sZ6L3_!!6000000005118-0-tps-160-160.jpg_Q75.jpg_.webp",
          "likeCount": 0,
          "skuInfo": "尺寸:17.3寸;颜色分类:曜石黑-四大隔层【旗舰版[-全新升级】]",
          "userName": "q***5"
        },
        {
          "commentScore": "5",
          "content": "挺好的，快递超快",
          "dateTime": "2026.03.22 09:23",
          "headPic": "https://gw.alicdn.com/imgextra/i3/O1CN01YXMxVW1ng5k8sZ6L3_!!6000000005118-0-tps-160-160.jpg_Q75.jpg_.webp",
          "images": [
            "//img.alicdn.com/imgextra/i4/4611686018427387153/O1CN016TGnUU2AVmQqMvMOE_!!4611686018427387153-0-tbbala.jpg"
          ],
          "likeCount": 0,
          "skuInfo": "尺寸:15.6寸;颜色分类:深空灰—四大隔层【升级版】",
          "userName": "t***1"
        },
        {
          "commentScore": "5",
          "content": "挺好的，背着不嘞肩膀，能放很多东西，用着很舒服",
          "dateTime": "2025.12.10 17:48",
          "headPic": "https://gw.alicdn.com/imgextra/i3/O1CN01YXMxVW1ng5k8sZ6L3_!!6000000005118-0-tps-160-160.jpg_Q75.jpg_.webp",
          "images": [
            "//img.alicdn.com/imgextra/i4/4611686018427383267/O1CN01x1Srk72APMrxzvIbp_!!4611686018427383267-0-rate.jpg"
          ],
          "likeCount": 0,
          "skuInfo": "尺寸:15.6寸;颜色分类:深空灰—四大隔层【标准版】",
          "userName": "t***0"
        },
        {
          "commentScore": "3",
          "content": "电脑的正面和侧面有天鹅绒的保护，但是底面部分太薄了",
          "dateTime": "2025.11.29 16:13",
          "headPic": "https://gw.alicdn.com/imgextra/i3/O1CN01YXMxVW1ng5k8sZ6L3_!!6000000005118-0-tps-160-160.jpg_Q75.jpg_.webp",
          "likeCount": 0,
          "skuInfo": "尺寸:17.3寸;颜色分类:深空灰-四大隔层【旗舰版[-全新升级】]",
          "userName": "z***s"
        },
        {
          "commentScore": "3",
          "content": "质量相比三年前差了些，可惜",
          "dateTime": "2026.03.13 10:52",
          "headPic": "https://gw.alicdn.com/imgextra/i3/O1CN01YXMxVW1ng5k8sZ6L3_!!6000000005118-0-tps-160-160.jpg_Q75.jpg_.webp",
          "likeCount": 0,
          "skuInfo": "尺寸:15.6寸;颜色分类:星光灰-四大隔层【旗舰版[-全新升级】]",
          "userName": "超***夜"
        },
        {
          "commentScore": "5",
          "content": "该用户未及时主动评价，系统默认好评",
          "dateTime": "2025.11.09 18:36",
          "headPic": "https://gw.alicdn.com/imgextra/i3/O1CN01YXMxVW1ng5k8sZ6L3_!!6000000005118-0-tps-160-160.jpg_Q75.jpg_.webp",
          "likeCount": 0,
          "skuInfo": "",
          "userName": "上***4"
        },
        {
          "commentScore": "5",
          "content": "该用户未及时主动评价，系统默认好评",
          "dateTime": "2025.11.15 10:53",
          "headPic": "https://gw.alicdn.com/imgextra/i3/O1CN01YXMxVW1ng5k8sZ6L3_!!6000000005118-0-tps-160-160.jpg_Q75.jpg_.webp",
          "likeCount": 0,
          "skuInfo": "",
          "userName": "晴***a"
        },
        {
          "commentScore": "5",
          "content": "该用户未及时主动评价，系统默认好评",
          "dateTime": "2025.12.26 09:04",
          "headPic": "https://gw.alicdn.com/imgextra/i3/O1CN01YXMxVW1ng5k8sZ6L3_!!6000000005118-0-tps-160-160.jpg_Q75.jpg_.webp",
          "likeCount": 0,
          "skuInfo": "",
          "userName": "刘***0"
        },
        {
          "commentScore": "5",
          "content": "该用户未及时主动评价，系统默认好评",
          "dateTime": "2026.01.10 14:55",
          "headPic": "https://gw.alicdn.com/imgextra/i3/O1CN01YXMxVW1ng5k8sZ6L3_!!6000000005118-0-tps-160-160.jpg_Q75.jpg_.webp",
          "likeCount": 0,
          "skuInfo": "",
          "userName": "叶***美"
        },
        {
          "commentScore": "5",
          "content": "该用户未及时主动评价，系统默认好评",
          "dateTime": "2025.12.26 09:05",
          "headPic": "https://gw.alicdn.com/imgextra/i3/O1CN01YXMxVW1ng5k8sZ6L3_!!6000000005118-0-tps-160-160.jpg_Q75.jpg_.webp",
          "likeCount": 0,
          "skuInfo": "",
          "userName": "t***3"
        },
        {
          "commentScore": "5",
          "content": "该用户未及时主动评价，系统默认好评",
          "dateTime": "2025.11.11 18:01",
          "headPic": "https://gw.alicdn.com/imgextra/i3/O1CN01YXMxVW1ng5k8sZ6L3_!!6000000005118-0-tps-160-160.jpg_Q75.jpg_.webp",
          "likeCount": 0,
          "skuInfo": "",
          "userName": "t***1"
        },
        {
          "commentScore": "5",
          "content": "该用户未及时主动评价，系统默认好评",
          "dateTime": "2025.12.12 14:31",
          "headPic": "https://gw.alicdn.com/imgextra/i3/O1CN01YXMxVW1ng5k8sZ6L3_!!6000000005118-0-tps-160-160.jpg_Q75.jpg_.webp",
          "likeCount": 0,
          "skuInfo": "",
          "userName": "t***1"
        },
        {
          "commentScore": "5",
          "content": "该用户未及时主动评价，系统默认好评",
          "dateTime": "2026.02.06 14:44",
          "headPic": "https://gw.alicdn.com/imgextra/i3/O1CN01YXMxVW1ng5k8sZ6L3_!!6000000005118-0-tps-160-160.jpg_Q75.jpg_.webp",
          "likeCount": 0,
          "skuInfo": "",
          "userName": "w***8"
        },
        {
          "commentScore": "5",
          "content": "该用户未及时主动评价，系统默认好评",
          "dateTime": "2025.12.10 16:52",
          "headPic": "https://gw.alicdn.com/imgextra/i3/O1CN01YXMxVW1ng5k8sZ6L3_!!6000000005118-0-tps-160-160.jpg_Q75.jpg_.webp",
          "likeCount": 0,
          "skuInfo": "",
          "userName": "t***0"
        },
        {
          "commentScore": "5",
          "content": "该用户未及时主动评价，系统默认好评",
          "dateTime": "2025.12.06 15:27",
          "headPic": "https://gw.alicdn.com/imgextra/i3/O1CN01YXMxVW1ng5k8sZ6L3_!!6000000005118-0-tps-160-160.jpg_Q75.jpg_.webp",
          "likeCount": 0,
          "skuInfo": "",
          "userName": "w***r"
        },
        {
          "commentScore": "5",
          "content": "该用户觉得商品非常好，给出好评",
          "dateTime": "2025.11.23 11:33",
          "headPic": "https://gw.alicdn.com/imgextra/i3/O1CN01YXMxVW1ng5k8sZ6L3_!!6000000005118-0-tps-160-160.jpg_Q75.jpg_.webp",
          "likeCount": 0,
          "skuInfo": "尺寸:17.3寸;颜色分类:深空灰-四大隔层【旗舰版[-全新升级】]",
          "userName": "t***6"
        },
        {
          "commentScore": "5",
          "content": "该用户未及时主动评价，系统默认好评",
          "dateTime": "2026.01.26 15:40",
          "headPic": "https://gw.alicdn.com/imgextra/i3/O1CN01YXMxVW1ng5k8sZ6L3_!!6000000005118-0-tps-160-160.jpg_Q75.jpg_.webp",
          "likeCount": 0,
          "skuInfo": "",
          "userName": "少***爷"
        },
        {
          "commentScore": "5",
          "content": "该用户未及时主动评价，系统默认好评",
          "dateTime": "2026.04.14 09:00",
          "headPic": "https://gw.alicdn.com/imgextra/i3/O1CN01YXMxVW1ng5k8sZ6L3_!!6000000005118-0-tps-160-160.jpg_Q75.jpg_.webp",
          "likeCount": 0,
          "skuInfo": "",
          "userName": "冒***q"
        },
        {
          "commentScore": "5",
          "content": "该用户未及时主动评价，系统默认好评",
          "dateTime": "2026.01.07 08:33",
          "headPic": "https://gw.alicdn.com/imgextra/i3/O1CN01YXMxVW1ng5k8sZ6L3_!!6000000005118-0-tps-160-160.jpg_Q75.jpg_.webp",
          "likeCount": 0,
          "skuInfo": "",
          "userName": "l***1"
        }
      ],
      "totalCount": "800+"
    },
    "seeMore": {
      "jumpUrlPrefix": "/item",
      "recommendUrl": "https://tui.taobao.com/recommend?appid=766&seller_rec_num=3&n=148&isIconsAdapter=false&lolSize=16&isLolCvr=true&isLolContextCvr=false&isCtrCvrSort=true&itemid=620210933491&sellerid=1782885107"
    },
    "seller": {
      "allItemCount": 5,
      "creditLevel": "15",
      "evaluates": [
        {
          "level": "1",
          "score": "4.9 ",
          "title": "物流服务",
          "type": "post"
        },
        {
          "level": "1",
          "score": "4.9 ",
          "title": "服务",
          "type": "serv"
        },
        {
          "level": "1",
          "score": "4.9 ",
          "title": "商品描述",
          "type": "desc"
        }
      ],
      "sellerType": "C",
      "shopCard": "本店共5件宝贝在热卖",
      "shopIcon": "//img.alicdn.com/imgextra//48/3d/TB1dW2aExz1gK0jSZSgSuuvwpXa.jpg",
      "shopId": 114078282,
      "shopName": "Structure数码自营店",
      "shopUrl": "//shop.m.taobao.com/shop/shop_index.htm?user_id=1782885107&item_id=620210933491",
      "showShopLinkIcon": false,
      "starts": "2014-10-08 12:40:12",
      "taoShopUrl": "//shop.m.taobao.com/shop/shop_index.htm?user_id=1782885107&item_id=620210933491",
      "userId": 1782885107
    },
    "service": {
      "remarkUrl": "https://img.alicdn.com/tfs/TB1FQ15c9RRMKJjy0FlXXXFepXa-1788-216.png"
    },
    "skuId": 4556854559028,
    "success": true,
    "mainItemInfo": {
      "afterCouponAmountPrice": "59.9",
      "hasSubsidy": "false",
      "itemId": "620210933491",
      "itemName": "笔记本电脑包16寸14男女适用苹果联想华为背包双肩包拯救者y9000p",
      "pic": "//img.alicdn.com/bao/uploaded/i1/1782885107/O1CN01q7NO8S1nb3JfVpcQP_!!1782885107.jpg",
      "pretaobaoAmt": "0.60",
      "promotionModel": {
        "promotiontaobaoModel": {
          "pretaobaoAmt": "0.60",
          "pretaobaoAmtDisplay": "￥0.60",
          "pretaobaoRate": "1.00",
          "pretaobaoRateDisplay": "1.00%"
        },
        "promotionPriceModel": {
          "promotionPrice": "59.90",
          "promotionPriceDescDisplay": "折后价",
          "promotionPriceDisplay": "￥59.90",
          "zkPrice": "59.90",
          "zkPriceDisplay": "￥59.90"
        },
        "promotionTagModel": [
          {
            "tagDisplay": "包邮",
            "tagType": "POST_FREE",
            "tagTypeDisplay": "POST_FREE"
          }
        ],
        "selectedCoupon": "false"
      },
      "scm": "taobao.0.0.taobao_markting-page_0",
      "tk": "1",
      "taobaoPromotionModel": {
        "finalPromotionInfo": {
          "finalPromotionPrice": "59.9"
        }
      },
      "url": "https://detail.tmall.com/?e=m%3D2%26s%3DEtvMcSrSqhhw4vFB6t2Z2ueEDrYVVa64juWlisr3dOdyINtkUhsv0HkMirKDepN%2B4Cob7w50eT8Um%2F7ndoAa1X8bwa%2FrvGmia2RI18yzDp%2Bdm859obdri3zXYP%2BgPImnUyNpxLfgKr0jWpzpm6nEC2nFn6x4rTe8r4xtRTCErO8tQuwrW4GPF1eLLpwa4V7Mil5TlYt9EAR%2BOjejOyKWmwfSrspENoTkymTD2e7Bu6rHrk0gRj84%2F6DS%2FKMH6nbVPaXg%2FKwnH88%3D&pvid=cbec265c-b877-45fa-acb1-7c242bfa6c20&app_pvid=59590_33.8.99.88_1461_1778209208450&ptl=floorId%3A83726%3BoriginalFloorId%3A83726%3Bpvid%3Acbec265c-b877-45fa-acb1-7c242bfa6c20%3Bapp_pvid%3A59590_33.8.99.88_1461_1778209208450&xId=504B9j1QEXxL7tGm4ogxEk3cHEHmqXwwRw1aWWuAY3ld9KsO7IPpuj55SWhLoauoB9skgwVHnzJFplcqgSTJ8icky0Bd9XRH4VDjGzdxDUuK&taobao_lens=lensId%3AAPP%401778209208%4021086358_0d37_19e05873893_e586%40024CFCg0RoFTlamckl78woeF%40eyJmbG9vcklkIjo4MzcyNn0ie%3Bscm%3Ataobao.0.0.taobao_markting-page_0&scm=taobao.0.0.taobao_markting-page_0"
    }
  },
  "message": null
}

