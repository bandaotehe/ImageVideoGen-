---
title: "淘宝和天猫商品搜索 API (V1)"
description: "获取淘宝和天猫商品搜索数据，包括标题、价格和图片，用于商品发现。"
---

# 淘宝和天猫商品搜索 API (V1)

<ApiTester 
  method="GET" 
  path="/api/taobao/search-item-list/v1" 
  summary="商品搜索 (V1)" 
  openapiDefinitionUrl="https://docs.justoneapi.com/openapi/taobao-and-tmall/product-search-v1-zh.json" 
  :parameters='[{"name":"token","in":"query","description":"此 API 服务的访问令牌。","required":true,"schema":{"type":"string"}},{"name":"keyword","in":"query","description":"搜索关键词。","required":true,"schema":{"type":"string"}},{"name":"sort","in":"query","description":"结果集的排序方式。\n\n可用值：\n- `_sale`：销量\n- `_bid`：价格：从高到低\n- `bid`：价格：从低到高\n- `_coefp`：通用","required":false,"schema":{"type":"string","default":"_sale","description":"Taobao Search Item List Sort Enum","enum":["_sale","_bid","bid","_coefp"]}},{"name":"tmall","in":"query","description":"是否将结果筛选为仅天猫商品。","required":false,"schema":{"type":"boolean","default":false}},{"name":"startPrice","in":"query","description":"最低价格筛选（包含）。","required":false,"schema":{"type":"string"}},{"name":"endPrice","in":"query","description":"最高价格筛选（包含）。","required":false,"schema":{"type":"string"}},{"name":"page","in":"query","description":"用于分页的页码。","required":false,"schema":{"type":"integer","format":"int32","default":1}}]' 
  :requestBody='null'
/>

<ApiHealthSection api="/api/taobao/search-item-list/v1" />

获取淘宝和天猫商品搜索数据，包括标题、价格和图片，用于商品发现。

## 请求参数

<div class="api-doc-table api-doc-table--params">

| 参数名 | 位置 | 类型 | 必填 | 默认值 | 说明 |
| --- | --- | --- | --- | --- | --- |
| `token` | query | `string` | 是 | - | 此 API 服务的访问令牌。 |
| `keyword` | query | `string` | 是 | - | 搜索关键词。 |
| `sort` | query | `string` | 否 | `_sale` | 结果集的排序方式。<br><br>可用值：<br>- `_sale`：销量<br>- `_bid`：价格：从高到低<br>- `bid`：价格：从低到高<br>- `_coefp`：通用 |
| `tmall` | query | `boolean` | 否 | `false` | 是否将结果筛选为仅天猫商品。 |
| `startPrice` | query | `string` | 否 | - | 最低价格筛选（包含）。 |
| `endPrice` | query | `string` | 否 | - | 最高价格筛选（包含）。 |
| `page` | query | `integer` | 否 | `1` | 用于分页的页码。 |

</div>

## 代码示例

::: tip 💡 环境说明
默认请使用 `https://api.justoneapi.com`（`prod-global`）。是否需要切换环境，建议以真实接口调用的完整耗时为准；如果您在中国大陆地区发现 `prod-global` 完整响应时间较长，或实测 `prod-cn` 更快，可以将代码中的基地址切换为 `http://47.117.133.51:30015`（`prod-cn`）。
:::

::: code-group

```bash [🐚 cURL]
curl -X GET "https://api.justoneapi.com/api/taobao/search-item-list/v1?token=YOUR_API_KEY&keyword=VALUE"
```

```text [🤖 AI 提示词]
我想使用 Just One API 提供的“商品搜索 (V1)”接口。
接口地址: https://api.justoneapi.com/api/taobao/search-item-list/v1
HTTP 方法: GET
身份验证: 在 URL 后添加查询参数“?token=您的API密钥”。
OpenAPI 定义: https://docs.justoneapi.com/openapi/taobao-and-tmall/product-search-v1-zh.json

请求参数说明:
- token (query): 此 API 服务的访问令牌。 (必填)
- keyword (query): 搜索关键词。 (必填)
- sort (query): 结果集的排序方式。

可用值：
- `_sale`：销量
- `_bid`：价格：从高到低
- `bid`：价格：从低到高
- `_coefp`：通用
- tmall (query): 是否将结果筛选为仅天猫商品。
- startPrice (query): 最低价格筛选（包含）。
- endPrice (query): 最高价格筛选（包含）。
- page (query): 用于分页的页码。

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

url = "https://api.justoneapi.com/api/taobao/search-item-list/v1?token=YOUR_API_KEY&keyword=VALUE"
response = requests.get(url)
print(response.json())
```

```js [🌐 JavaScript]
const response = await fetch("https://api.justoneapi.com/api/taobao/search-item-list/v1?token=YOUR_API_KEY&keyword=VALUE", {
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
            .uri(URI.create("https://api.justoneapi.com/api/taobao/search-item-list/v1?token=YOUR_API_KEY&keyword=VALUE"))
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
	url := "https://api.justoneapi.com/api/taobao/search-item-list/v1?token=YOUR_API_KEY&keyword=VALUE"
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
curl_setopt($ch, CURLOPT_URL, "https://api.justoneapi.com/api/taobao/search-item-list/v1?token=YOUR_API_KEY&keyword=VALUE");
curl_setopt($ch, CURLOPT_RETURNTRANSFER, true);
curl_setopt($ch, CURLOPT_CUSTOMREQUEST, "GET");
$response = curl_exec($ch);
curl_close($ch);
echo $response;
```

:::

<div style="text-align: right; margin-top: -20px; margin-bottom: 20px;">
<a href="/openapi/taobao-and-tmall/product-search-v1-zh.json" target="_blank" style="font-size: 12px; color: var(--vp-c-text-3); text-decoration: none; opacity: 0.8;">[OpenAPI 定义 (JSON)]</a>
</div>

## 响应结果示例
{
  "code": 0,
  "data": {
    "code": "SUCCESS",
    "extraMap": {
      "MtopCostMillis": 96
    },
    "model": {
      "brandList": [
        {
          "brandId": 1116992510,
          "brandName": "徽味和",
          "count": 11
        },
        {
          "brandId": 3475727,
          "brandName": "欧贝拉",
          "count": 10
        },
        {
          "brandId": 194954687,
          "brandName": "其妙",
          "count": 48
        },
        {
          "brandId": 1466344051,
          "brandName": "LAO XIAN SHENG FOOD/老先生食品",
          "count": 0
        },
        {
          "brandId": 9550963,
          "brandName": "沈大成",
          "count": 23
        },
        {
          "brandId": 8339639,
          "brandName": "知味观",
          "count": 21
        },
        {
          "brandId": 92540,
          "brandName": "稻香村",
          "count": 96
        },
        {
          "brandId": 25320736,
          "brandName": "友臣",
          "count": 14
        },
        {
          "brandId": 139429029,
          "brandName": "口口妙",
          "count": 0
        },
        {
          "brandId": 1863329994,
          "brandName": "零趣（食品）",
          "count": 19
        },
        {
          "brandId": 6370618910,
          "brandName": "比比赞（食品类）",
          "count": 83
        },
        {
          "brandId": 19540673,
          "brandName": "老顾客",
          "count": 0
        },
        {
          "brandId": 855252721,
          "brandName": "乡气",
          "count": 39
        },
        {
          "brandId": 11714362,
          "brandName": "BE＆CHEERY/百草味",
          "count": 25
        },
        {
          "brandId": 152974195,
          "brandName": "jiahua food/嘉华",
          "count": 33
        },
        {
          "brandId": 92543,
          "brandName": "御食园",
          "count": 66
        },
        {
          "brandId": 277214113,
          "brandName": "welcome/惠康",
          "count": 0
        },
        {
          "brandId": 191098186,
          "brandName": "轩妈",
          "count": 1
        },
        {
          "brandId": 1475188323,
          "brandName": "新邻坊",
          "count": 0
        },
        {
          "brandId": 4539516,
          "brandName": "五芳斋",
          "count": 15
        },
        {
          "brandId": 265718902,
          "brandName": "老盛",
          "count": 0
        },
        {
          "brandId": 540536139,
          "brandName": "上好旺",
          "count": 0
        },
        {
          "brandId": 11229217,
          "brandName": "老潮夫",
          "count": 23
        },
        {
          "brandId": 7724367,
          "brandName": "良品铺子",
          "count": 12
        },
        {
          "brandId": 147280915,
          "brandName": "Three Squirrels/三只松鼠",
          "count": 46
        },
        {
          "brandId": 266818727,
          "brandName": "润之禧",
          "count": 0
        },
        {
          "brandId": 308328652,
          "brandName": "吴玉源",
          "count": 19
        },
        {
          "brandId": 280064842,
          "brandName": "YUMMYHi/丫眯乐",
          "count": 1
        },
        {
          "brandId": 33480,
          "brandName": "杏花楼",
          "count": 28
        },
        {
          "brandId": 119079,
          "brandName": "盼盼",
          "count": 10
        },
        {
          "brandId": 16931506,
          "brandName": "葡记",
          "count": 0
        },
        {
          "brandId": 2661030872,
          "brandName": "爱尚亿园",
          "count": 0
        },
        {
          "brandId": 1961203199,
          "brandName": "都乐梦",
          "count": 4
        },
        {
          "brandId": 65530419,
          "brandName": "阿婆家的",
          "count": 1
        },
        {
          "brandId": 15319730,
          "brandName": "北京稻香村",
          "count": 109
        },
        {
          "brandId": 28908436,
          "brandName": "杨先生",
          "count": 11
        }
      ],
      "costMillis": 96,
      "extraMap": {
        "WorldsearchIP": "33.44.173.30",
        "WorldsearchName": "worldsearch033044173030.center.na620",
        "EndpointHost": "33.78.51.67",
        "sp_status": "OK",
        "Endpoint": "taobao_item",
        "afterSearchCostMillis": 0
      },
      "itemList": [
        {
          "cityEn": "",
          "commentCount": "",
          "discntPriceYuan": 14.9,
          "discntRate": 373,
          "discntType": "优惠价",
          "extraMap": {},
          "fahuoDsr": "487",
          "frontStock": 92697,
          "fuwuDsr": "486",
          "hasTongkuan": false,
          "hasXiangsi": false,
          "itemGradeAvg": 0,
          "itemId": 638549822878,
          "itemLoc": "湖南 长沙",
          "itemName": "皇家小虎手抓饼面饼皮正品旗舰店早餐半成品美食葱油煎饼卷饼商用",
          "itemNameEn": "",
          "itemSubName": "猪油起酥 千层酥脆 无需解冻 3分钟营养早餐",
          "itemSubNameEn": "",
          "itemType": "b",
          "miaoshuDsr": "484",
          "options": 17750295040,
          "orderPayUV": "1万+",
          "picUrl": "i2/3578271683/O1CN013v45XU1OIrg7zeMMP_!!4611686018427385795-0-item_pic.jpg",
          "picUrlFull": "https://g.search.alicdn.com/img/bao/uploaded/i4/i2/3578271683/O1CN013v45XU1OIrg7zeMMP_!!4611686018427385795-0-item_pic.jpg",
          "picUrlList": [
            "i1/3578271683/O1CN01HjLE5T1OIrYaObHf5_!!3578271683.jpg",
            "i2/3578271683/O1CN01J6mXmM1OIrYhMZYVL_!!3578271683.jpg",
            "i2/3578271683/O1CN01CUqj0W1OIrYlMI7qO_!!3578271683.jpg",
            "i3/3578271683/O1CN01PboOgH1OIrYj7ZJto_!!3578271683.jpg"
          ],
          "priceFen": 39900,
          "priceYuanDouble": 399,
          "priceZKFen": 1490,
          "priceZKYuanDouble": 14.9,
          "prodId": 1795009648,
          "provEn": "",
          "sellerGoodrat": 10000,
          "sellerLevel": 18,
          "sellerLoc": "上海 上海",
          "serviceList": [],
          "shopId": 3578271683,
          "shopName": "皇家小虎旗舰店",
          "spuId": 8750681503,
          "tagList": [],
          "tmcTagList": [
            "47109",
            "47887",
            "100047109",
            "47213",
            "47664",
            "100047664",
            "100047887",
            "100047213",
            "100047260",
            "100048297",
            "100048299",
            "100047342",
            "100047670",
            "100047350",
            "48299",
            "47342",
            "48297",
            "47670",
            "47350",
            "47260"
          ],
          "userTag": 18014535948435464,
          "userType": 1,
          "vidname": ""
        },
        {
          "cityEn": "",
          "commentCount": "",
          "discntPriceYuan": 25.5,
          "discntRate": 3191,
          "discntType": "优惠价",
          "extraMap": {},
          "fahuoDsr": "491",
          "frontStock": 18033,
          "fuwuDsr": "491",
          "hasTongkuan": false,
          "hasXiangsi": false,
          "itemGradeAvg": 0,
          "itemId": 563825877904,
          "itemLoc": "上海",
          "itemName": "韩国进口不倒翁速食泡面袋装方便面金拉面辣味韩式拉面夜宵美食",
          "itemNameEn": "",
          "itemSubName": "明星同款 | 快速方便 | 汤底浓郁",
          "itemSubNameEn": "",
          "itemType": "b",
          "miaoshuDsr": "488",
          "options": 90353485274415620,
          "orderPayUV": "1万+",
          "picUrl": "i3/6000000005097/O1CN01GemdM31nWTsvNVKrb_!!6000000005097-0-sm.jpg",
          "picUrlFull": "https://g.search1.alicdn.com/img/bao/uploaded/i4/i3/6000000005097/O1CN01GemdM31nWTsvNVKrb_!!6000000005097-0-sm.jpg",
          "picUrlList": [
            "i3/6000000002960/O1CN01ymRLMg1XjjTWvCfAW_!!6000000002960-0-at.jpg",
            "i1/725677994/O1CN01SrRZ7w28vIsJVrUQz_!!725677994.jpg",
            "i4/725677994/O1CN010IIBXK28vIsLccuT9_!!725677994.jpg",
            "i4/6000000006214/O1CN01eMZdYK1vm4H0YkbUt_!!6000000006214-0-at.jpg"
          ],
          "priceFen": 7990,
          "priceYuanDouble": 79.9,
          "priceZKFen": 2550,
          "priceZKYuanDouble": 25.5,
          "prodId": 564513114,
          "provEn": "",
          "sellerGoodrat": 10000,
          "sellerLevel": 20,
          "sellerLoc": "上海 上海",
          "serviceList": [],
          "shopId": 725677994,
          "shopName": "天猫超市",
          "spuId": 923217209,
          "tagList": [],
          "tmcTagList": [
            "47109",
            "47887",
            "100047109",
            "47213",
            "47664",
            "100047664",
            "100047887",
            "100047213",
            "100048300",
            "100047260",
            "100048297",
            "100048299",
            "100047342",
            "100047670",
            "100047350",
            "48299",
            "48300",
            "47342",
            "48297",
            "47670",
            "47350",
            "47260"
          ],
          "userTag": 1170937140066910200,
          "userType": 1,
          "vidname": ""
        },
        {
          "cityEn": "",
          "commentCount": "",
          "discntPriceYuan": 7.5,
          "discntRate": 961,
          "discntType": "优惠价",
          "extraMap": {},
          "fahuoDsr": "480",
          "frontStock": 312751,
          "fuwuDsr": "479",
          "hasTongkuan": false,
          "hasXiangsi": false,
          "itemGradeAvg": 0,
          "itemId": 678932283519,
          "itemLoc": "安徽 黄山",
          "itemName": "中华老字号桃酥传统手工美食老式糕点心饼干休闲食品特产零食小吃",
          "itemNameEn": "",
          "itemSubName": "中华老字号 经典老式桃酥",
          "itemSubNameEn": "",
          "itemType": "b",
          "miaoshuDsr": "474",
          "options": 570425345,
          "orderPayUV": "1万+",
          "picUrl": "i4/2780349775/O1CN01XTNxbM2M50dkAdfId_!!4611686018427381071-0-item_pic.jpg",
          "picUrlFull": "https://g.search2.alicdn.com/img/bao/uploaded/i4/i4/2780349775/O1CN01XTNxbM2M50dkAdfId_!!4611686018427381071-0-item_pic.jpg",
          "picUrlList": [
            "i2/2780349775/O1CN01VFpqhB2M50JFJpR3P_!!2780349775.jpg",
            "i1/2780349775/O1CN01JE7ZZp2M50J9sa0bK_!!2780349775.png",
            "i3/2780349775/O1CN013ptpsj2M50JJdAzo2_!!2780349775.jpg"
          ],
          "priceFen": 7800,
          "priceYuanDouble": 78,
          "priceZKFen": 750,
          "priceZKYuanDouble": 7.5,
          "prodId": 655706586,
          "provEn": "",
          "sellerGoodrat": 10000,
          "sellerLevel": 18,
          "sellerLoc": "安徽 黄山",
          "serviceList": [],
          "shopId": 2780349775,
          "shopName": "徽味和旗舰店",
          "spuId": 2575430445,
          "tagList": [],
          "tmcTagList": [
            "100048297",
            "48297"
          ],
          "userTag": 18014535948435456,
          "userType": 1,
          "vidname": ""
        },
        {
          "cityEn": "",
          "commentCount": "",
          "discntPriceYuan": 11.05,
          "discntRate": 4437,
          "discntType": "优惠价",
          "extraMap": {},
          "fahuoDsr": "491",
          "frontStock": 13408,
          "fuwuDsr": "491",
          "hasTongkuan": false,
          "hasXiangsi": false,
          "itemGradeAvg": 0,
          "itemId": 854378539175,
          "itemLoc": "上海",
          "itemName": "好丽友好多鱼3连包休闲零食儿童薯片零嘴美食膨化礼包小吃99g*1盒",
          "itemNameEn": "",
          "itemSubName": "好丽友 | 好多鱼 | 酥酥脆脆",
          "itemSubNameEn": "",
          "itemType": "b",
          "miaoshuDsr": "488",
          "options": 18295874056618496,
          "orderPayUV": "1万+",
          "picUrl": "i3/6000000003873/O1CN01hzFYeD1eTt6Mwo37w_!!6000000003873-0-sm.jpg",
          "picUrlFull": "https://g.search3.alicdn.com/img/bao/uploaded/i4/i3/6000000003873/O1CN01hzFYeD1eTt6Mwo37w_!!6000000003873-0-sm.jpg",
          "picUrlList": [
            "i3/6000000001954/O1CN01maj5DD1QIyxJfFdYo_!!6000000001954-0-at.jpg",
            "i1/6000000000112/O1CN016QvzGy1ChLP0jlfIz_!!6000000000112-0-at.jpg",
            "i1/6000000006430/O1CN01i9jIMc1xMzkKGAVZe_!!6000000006430-0-at.jpg",
            "i2/6000000003001/O1CN01ESUKB41Y2VdWvNy6a_!!6000000003001-0-at.jpg"
          ],
          "priceFen": 2490,
          "priceYuanDouble": 24.9,
          "priceZKFen": 1105,
          "priceZKYuanDouble": 11.05,
          "provEn": "",
          "sellerGoodrat": 10000,
          "sellerLevel": 20,
          "sellerLoc": "上海 上海",
          "serviceList": [],
          "shopId": 725677994,
          "shopName": "天猫超市",
          "spuId": 221605601,
          "tagList": [],
          "tmcTagList": [
            "47109",
            "47887",
            "100047109",
            "47213",
            "47664",
            "100047664",
            "100047887",
            "100047213",
            "100048300",
            "100047260",
            "100048297",
            "100048299",
            "100047670",
            "48299",
            "48300",
            "48297",
            "47670",
            "47260"
          ],
          "userTag": 1170937140066910200,
          "userType": 1,
          "vidname": ""
        },
        {
          "cityEn": "",
          "commentCount": "",
          "discntPriceYuan": 9.8,
          "discntRate": 3072,
          "discntType": "优惠价",
          "extraMap": {},
          "fahuoDsr": "491",
          "frontStock": 29507,
          "fuwuDsr": "491",
          "hasTongkuan": false,
          "hasXiangsi": false,
          "itemGradeAvg": 0,
          "itemId": 650431314324,
          "itemLoc": "上海",
          "itemName": "HoangLong黄龙绿豆糕点网红怀旧休闲零食美食手工糕点送礼早餐",
          "itemNameEn": "",
          "itemSubName": "越南进口",
          "itemSubNameEn": "",
          "itemType": "b",
          "miaoshuDsr": "488",
          "options": 90353485274415620,
          "orderPayUV": "1万+",
          "picUrl": "i2/6000000001960/O1CN0130hTqF1QLjQaUOANg_!!6000000001960-0-sm.jpg",
          "picUrlFull": "https://g.search.alicdn.com/img/bao/uploaded/i4/i2/6000000001960/O1CN0130hTqF1QLjQaUOANg_!!6000000001960-0-sm.jpg",
          "picUrlList": [
            "i1/6000000004546/O1CN01kuPI8B1jS7TSLhXr2_!!6000000004546-0-at.jpg",
            "i3/6000000001368/O1CN01TuFNYm1LyamHq5OJl_!!6000000001368-0-at.jpg",
            "i1/6000000007859/O1CN01KlqYtp27vTdkpjaa9_!!6000000007859-0-at.jpg",
            "i3/6000000005467/O1CN01HPdVfR1qFwPPgA06r_!!6000000005467-0-at.jpg"
          ],
          "priceFen": 3190,
          "priceYuanDouble": 31.9,
          "priceZKFen": 980,
          "priceZKYuanDouble": 9.8,
          "prodId": 1177843866,
          "provEn": "",
          "sellerGoodrat": 10000,
          "sellerLevel": 20,
          "sellerLoc": "上海 上海",
          "serviceList": [],
          "shopId": 725677994,
          "shopName": "天猫超市",
          "spuId": 2075717280,
          "tagList": [],
          "tmcTagList": [
            "47109",
            "47887",
            "100047109",
            "47664",
            "100047664",
            "100047887",
            "100048300",
            "100048297",
            "100048299",
            "100047342",
            "100047670",
            "100047350",
            "48299",
            "48300",
            "47342",
            "48297",
            "47670",
            "47350"
          ],
          "userTag": 1170937140066910200,
          "userType": 1,
          "vidname": ""
        },
        {
          "cityEn": "",
          "commentCount": "",
          "discntPriceYuan": 19.8,
          "discntRate": 6875,
          "discntType": "优惠价",
          "extraMap": {},
          "fahuoDsr": "488",
          "frontStock": 385842,
          "fuwuDsr": "487",
          "hasTongkuan": false,
          "hasXiangsi": false,
          "itemGradeAvg": 0,
          "itemId": 619692267191,
          "itemLoc": "江苏 南通",
          "itemName": "钱家香老卤鸭脖熟食卤味小吃休闲零食鸭脖子散装鸭肉类浙江美食",
          "itemNameEn": "",
          "itemSubName": "每一口都是味蕾的享受，【500g约8袋】",
          "itemSubNameEn": "",
          "itemType": "b",
          "miaoshuDsr": "484",
          "options": 17750295040,
          "orderPayUV": "1000+",
          "picUrl": "i1/2208046333922/O1CN01mVnTD91eqKSNy2zYV_!!4611686018427387874-0-item_pic.jpg",
          "picUrlFull": "https://g.search1.alicdn.com/img/bao/uploaded/i4/i1/2208046333922/O1CN01mVnTD91eqKSNy2zYV_!!4611686018427387874-0-item_pic.jpg",
          "picUrlList": [
            "i1/2208046333922/O1CN01PN90pu1eqKNpS3UmF_!!2208046333922.jpg",
            "i2/2208046333922/O1CN018hfXpt1eqKMg5KIZk_!!2208046333922.jpg",
            "i4/2208046333922/O1CN01jXsdM61eqK1lAWbEX_!!2208046333922.jpg",
            "i3/2208046333922/O1CN01caq2KA1eqKMdoYkAl_!!2208046333922.jpg"
          ],
          "priceFen": 2880,
          "priceYuanDouble": 28.8,
          "priceZKFen": 1980,
          "priceZKYuanDouble": 19.8,
          "prodId": 1413700901,
          "provEn": "",
          "sellerGoodrat": 10000,
          "sellerLevel": 15,
          "sellerLoc": "",
          "serviceList": [],
          "shopId": 2208046333922,
          "shopName": "钱家香旗舰店",
          "spuId": 1339011712,
          "tagList": [],
          "tmcTagList": [
            "47887",
            "47664",
            "100047664",
            "100047887",
            "100048300",
            "100048297",
            "100048299",
            "100047342",
            "100047670",
            "100047350",
            "48299",
            "48300",
            "47342",
            "48297",
            "47670",
            "47350"
          ],
          "userTag": 18014535948435456,
          "userType": 1,
          "vidname": ""
        },
        {
          "cityEn": "",
          "commentCount": "",
          "discntPriceYuan": 12.4,
          "discntRate": 1910,
          "discntType": "优惠价",
          "extraMap": {},
          "fahuoDsr": "479",
          "frontStock": 242720,
          "fuwuDsr": "478",
          "hasTongkuan": false,
          "hasXiangsi": false,
          "itemGradeAvg": 0,
          "itemId": 625378132982,
          "itemLoc": "山东 日照",
          "itemName": "葱油饼老上海正宗手抓饼皮旗舰店早餐半成品美食食品千层葱花煎饼",
          "itemNameEn": "",
          "itemSubName": "",
          "itemSubNameEn": "",
          "itemType": "b",
          "miaoshuDsr": "470",
          "options": 17750294528,
          "orderPayUV": "1000+",
          "picUrl": "i3/3314768299/O1CN01rSvo5z2BAzuEvIYVH_!!0-item_pic.jpg",
          "picUrlFull": "https://g.search2.alicdn.com/img/bao/uploaded/i4/i3/3314768299/O1CN01rSvo5z2BAzuEvIYVH_!!0-item_pic.jpg",
          "picUrlList": [
            "i2/3314768299/O1CN01EPXYI12BAztN0IXsk_!!3314768299.jpg",
            "i4/3314768299/O1CN01wzB8yc2BAztN0IXsw_!!3314768299.jpg",
            "i4/3314768299/O1CN01ayMem02BAztR3c83b_!!3314768299.jpg",
            "i1/3314768299/O1CN01bCWeuz2BAztOKaZEv_!!3314768299.jpg"
          ],
          "priceFen": 6490,
          "priceYuanDouble": 64.9,
          "priceZKFen": 1240,
          "priceZKYuanDouble": 12.4,
          "prodId": 1260696087,
          "provEn": "",
          "sellerGoodrat": 10000,
          "sellerLevel": 18,
          "sellerLoc": "",
          "serviceList": [],
          "shopId": 3314768299,
          "shopName": "九岭夼旗舰店",
          "spuId": 8771918808,
          "tagList": [],
          "tmcTagList": [
            "47109",
            "47887",
            "100047109",
            "47664",
            "100047664",
            "100047887",
            "100048300",
            "100047260",
            "100048297",
            "100048299",
            "100047342",
            "100047670",
            "100047350",
            "48299",
            "48300",
            "47342",
            "48297",
            "47670",
            "47350",
            "47260"
          ],
          "userTag": 18014535948435456,
          "userType": 1,
          "vidname": ""
        },
        {
          "cityEn": "",
          "commentCount": "",
          "discntPriceYuan": 11.9,
          "discntRate": 3979,
          "discntType": "优惠价",
          "extraMap": {},
          "fahuoDsr": "488",
          "frontStock": 7597,
          "fuwuDsr": "488",
          "hasTongkuan": false,
          "hasXiangsi": false,
          "itemGradeAvg": 0,
          "itemId": 705251895845,
          "itemLoc": "江苏 南京",
          "itemName": "泸溪河桃酥糕点心饼干酥饼休闲零食无糖桃酥核桃酥礼盒特产美食",
          "itemNameEn": "",
          "itemSubName": "传统中式糕点 家庭装桃酥！",
          "itemSubNameEn": "",
          "itemType": "b",
          "miaoshuDsr": "487",
          "options": 570425856,
          "orderPayUV": "1000+",
          "picUrl": "i3/2201469456119/O1CN01HjArIV1v4YeYrVcjb_!!4611686018427383543-0-item_pic.jpg",
          "picUrlFull": "https://g.search3.alicdn.com/img/bao/uploaded/i4/i3/2201469456119/O1CN01HjArIV1v4YeYrVcjb_!!4611686018427383543-0-item_pic.jpg",
          "picUrlList": [
            "i1/2201469456119/O1CN01DAvYCW1v4YdyYaiFw_!!2201469456119.jpg",
            "i3/2201469456119/O1CN01sbRCDE1v4YdyMzTjk_!!2201469456119.jpg",
            "i1/2201469456119/O1CN017X05Fq1v4YcLUu3r7_!!2201469456119.jpg",
            "i2/2201469456119/O1CN01CGirAI1v4YcM1D2UP_!!2201469456119.jpg"
          ],
          "priceFen": 2990,
          "priceYuanDouble": 29.9,
          "priceZKFen": 1190,
          "priceZKYuanDouble": 11.9,
          "prodId": 1856299278,
          "provEn": "",
          "sellerGoodrat": 10000,
          "sellerLevel": 16,
          "sellerLoc": "",
          "serviceList": [],
          "shopId": 2201469456119,
          "shopName": "泸溪河旗舰店",
          "spuId": 3762831423,
          "tagList": [],
          "tmcTagList": [
            "47887",
            "47664",
            "100047664",
            "100047887",
            "100048300",
            "100047260",
            "100048297",
            "100048299",
            "100047342",
            "100047670",
            "100047350",
            "48299",
            "48300",
            "47342",
            "48297",
            "47670",
            "47350",
            "47260"
          ],
          "userTag": 18014535948435456,
          "userType": 1,
          "vidname": ""
        },
        {
          "cityEn": "",
          "commentCount": "",
          "discntPriceYuan": 12.4,
          "discntRate": 1797,
          "discntType": "优惠价",
          "extraMap": {},
          "fahuoDsr": "479",
          "frontStock": 50564606,
          "fuwuDsr": "478",
          "hasTongkuan": false,
          "hasXiangsi": false,
          "itemGradeAvg": 0,
          "itemId": 612892354031,
          "itemLoc": "山东 菏泽",
          "itemName": "手抓饼面饼皮原味正品旗舰店家庭早餐半成品美食食品煎葱油饼商用",
          "itemNameEn": "",
          "itemSubName": "",
          "itemSubNameEn": "",
          "itemType": "b",
          "miaoshuDsr": "470",
          "options": 281492727005184,
          "orderPayUV": "1000+",
          "picUrl": "i1/3314768299/O1CN01HRu7sC2BAzumoEyAo_!!0-item_pic.jpg",
          "picUrlFull": "https://g.search.alicdn.com/img/bao/uploaded/i4/i1/3314768299/O1CN01HRu7sC2BAzumoEyAo_!!0-item_pic.jpg",
          "picUrlList": [
            "i2/3314768299/O1CN01hpAfk82BAzumgmkAn_!!0-item_pic.jpg",
            "i3/3314768299/O1CN01hqTVkh2BAztMnQ3h0_!!3314768299.jpg",
            "i1/3314768299/O1CN01qAlgzH2BAztNG1gOX_!!3314768299.jpg",
            "i3/3314768299/O1CN014Y1KFk2BAztLGlkiz_!!3314768299.jpg"
          ],
          "priceFen": 6900,
          "priceYuanDouble": 69,
          "priceZKFen": 1240,
          "priceZKYuanDouble": 12.4,
          "prodId": 8117367,
          "provEn": "",
          "sellerGoodrat": 10000,
          "sellerLevel": 18,
          "sellerLoc": "",
          "serviceList": [],
          "shopId": 3314768299,
          "shopName": "九岭夼旗舰店",
          "spuId": 8771918808,
          "tagList": [],
          "tmcTagList": [
            "47109",
            "47887",
            "100047109",
            "47664",
            "100047664",
            "100047887",
            "100048300",
            "100047260",
            "100048297",
            "100048299",
            "100047342",
            "100047670",
            "100047350",
            "48299",
            "48300",
            "47342",
            "48297",
            "47670",
            "47350",
            "47260"
          ],
          "userTag": 18014535948435456,
          "userType": 1,
          "vidname": ""
        },
        {
          "cityEn": "",
          "commentCount": "",
          "discntPriceYuan": 5.04,
          "discntRate": 5625,
          "discntType": "特价秒杀",
          "extraMap": {},
          "fahuoDsr": "484",
          "frontStock": 29598,
          "fuwuDsr": "484",
          "hasTongkuan": false,
          "hasXiangsi": false,
          "itemGradeAvg": 0,
          "itemId": 996261370167,
          "itemLoc": "福建 厦门",
          "itemName": "紫薯饼老式传统糕点面包早餐美食充饥解馋健康小零食小吃休闲食品",
          "itemNameEn": "",
          "itemSubName": "",
          "itemSubNameEn": "",
          "itemType": "b",
          "miaoshuDsr": "482",
          "options": 570425344,
          "orderPayUV": "1000+",
          "picUrl": "i4/2210920645553/O1CN01vcSoT51qtKSa7Z7Nt_!!4611686018427380657-0-item_pic.jpg",
          "picUrlFull": "https://g.search1.alicdn.com/img/bao/uploaded/i4/i4/2210920645553/O1CN01vcSoT51qtKSa7Z7Nt_!!4611686018427380657-0-item_pic.jpg",
          "picUrlList": [
            "i2/2210920645553/O1CN01W6LfB51qtKRTQZ6kK_!!2210920645553.jpg",
            "i4/2210920645553/O1CN01Dok5al1qtKSaOE6nO_!!2210920645553.jpg",
            "i1/2210920645553/O1CN01qdifcL1qtKRUcbJvV_!!2210920645553.jpg",
            "i1/2210920645553/O1CN01P3RR9Y1qtKTvS3Gg5_!!2210920645553.jpg"
          ],
          "priceFen": 896,
          "priceYuanDouble": 8.96,
          "priceZKFen": 504,
          "priceZKYuanDouble": 5.04,
          "prodId": 1744028240,
          "provEn": "",
          "sellerGoodrat": 10000,
          "sellerLevel": 15,
          "sellerLoc": "",
          "serviceList": [],
          "shopId": 2210920645553,
          "shopName": "怪兽考拉食品专营店",
          "spuId": 8865215542,
          "tagList": [],
          "tmcTagList": [],
          "userTag": 18014535948435456,
          "userType": 1,
          "vidname": ""
        }
      ],
      "page": {
        "nextNo": 2,
        "pageNo": 1,
        "pageSize": 10,
        "prevNo": 1,
        "showBegin": 1,
        "showEnd": 3,
        "totalItems": 188039,
        "totalPages": 18804
      },
      "propertyList": [
        {
          "flag": "qp_commend",
          "pid": 122450261,
          "pname": "省份",
          "valueList": [
            {
              "count": 1453,
              "flag": "qp_commend",
              "vid": 52863,
              "vname": "福建省"
            },
            {
              "count": 776,
              "flag": "qp_commend",
              "vid": 52852,
              "vname": "安徽省"
            },
            {
              "count": 1458,
              "flag": "qp_commend",
              "vid": 52860,
              "vname": "浙江省"
            },
            {
              "count": 1024,
              "flag": "qp_commend",
              "vid": 52849,
              "vname": "河南省"
            },
            {
              "count": 1819,
              "flag": "qp_commend",
              "vid": 52862,
              "vname": "广东省"
            },
            {
              "count": 777,
              "flag": "qp_commend",
              "vid": 29423,
              "vname": "上海"
            },
            {
              "count": 720,
              "flag": "qp_commend",
              "vid": 29400,
              "vname": "北京"
            },
            {
              "count": 1512,
              "flag": "qp_commend",
              "vid": 52855,
              "vname": "江苏省"
            },
            {
              "count": 585,
              "flag": "qp_commend",
              "vid": 52858,
              "vname": "云南省"
            },
            {
              "count": 942,
              "flag": "qp_commend",
              "vid": 52856,
              "vname": "四川省"
            },
            {
              "count": 1168,
              "flag": "qp_commend",
              "vid": 52850,
              "vname": "山东省"
            },
            {
              "count": 398,
              "flag": "qp_commend",
              "vid": 52853,
              "vname": "湖北省"
            },
            {
              "count": 390,
              "flag": "qp_commend",
              "vid": 3296643,
              "vname": "广西壮族自治区"
            },
            {
              "count": 488,
              "flag": "qp_commend",
              "vid": 52843,
              "vname": "吉林省"
            },
            {
              "count": 190,
              "flag": "qp_commend",
              "vid": 52851,
              "vname": "山西省"
            },
            {
              "count": 117,
              "flag": "qp_commend",
              "vid": 29428,
              "vname": "天津"
            },
            {
              "count": 738,
              "flag": "qp_commend",
              "vid": 52854,
              "vname": "湖南省"
            },
            {
              "count": 327,
              "flag": "qp_commend",
              "vid": 52845,
              "vname": "河北省"
            },
            {
              "count": 463,
              "flag": "qp_commend",
              "vid": 3296646,
              "vname": "新疆维吾尔自治区"
            },
            {
              "count": 1282,
              "flag": "qp_commend",
              "vid": 52848,
              "vname": "陕西省"
            }
          ]
        },
        {
          "flag": "qp_commend",
          "pid": 122216446,
          "pname": "糕点种类",
          "valueList": [
            {
              "count": 125,
              "flag": "qp_commend",
              "vid": 14226637,
              "vname": "蛋黄酥"
            },
            {
              "count": 148,
              "flag": "qp_commend",
              "vid": 42546,
              "vname": "麻花"
            },
            {
              "count": 49,
              "flag": "qp_commend",
              "vid": 14961484,
              "vname": "肉松饼"
            },
            {
              "count": 171,
              "flag": "qp_commend",
              "vid": 42548,
              "vname": "烧饼"
            },
            {
              "count": 119,
              "flag": "qp_commend",
              "vid": 92552,
              "vname": "绿豆糕"
            },
            {
              "count": 110,
              "flag": "qp_commend",
              "vid": 14192939,
              "vname": "桃酥"
            },
            {
              "count": 94,
              "flag": "qp_commend",
              "vid": 14771589,
              "vname": "鲜花饼"
            },
            {
              "count": 29,
              "flag": "qp_commend",
              "vid": 11824573,
              "vname": "馅饼"
            },
            {
              "count": 47,
              "flag": "qp_commend",
              "vid": 119090,
              "vname": "组合系列"
            },
            {
              "count": 51,
              "flag": "qp_commend",
              "vid": 9726697,
              "vname": "酥饼"
            },
            {
              "count": 118,
              "flag": "qp_commend",
              "vid": 13202464,
              "vname": "桂花糕"
            },
            {
              "count": 126,
              "flag": "qp_commend",
              "vid": 102657,
              "vname": "蛋糕"
            },
            {
              "count": 54,
              "flag": "qp_commend",
              "vid": 92560,
              "vname": "沙琪玛"
            },
            {
              "count": 23,
              "flag": "qp_commend",
              "vid": 15121012,
              "vname": "麻薯"
            },
            {
              "count": 101,
              "flag": "qp_commend",
              "vid": 92545,
              "vname": "龙须酥"
            },
            {
              "count": 33,
              "flag": "qp_commend",
              "vid": 92558,
              "vname": "芝麻糕"
            },
            {
              "count": 43,
              "flag": "qp_commend",
              "vid": 15956428,
              "vname": "太谷饼"
            },
            {
              "count": 27,
              "flag": "qp_commend",
              "vid": 92555,
              "vname": "云片糕"
            },
            {
              "count": 21,
              "flag": "qp_commend",
              "vid": 10293484,
              "vname": "驴打滚"
            },
            {
              "count": 19,
              "flag": "qp_commend",
              "vid": 10293438,
              "vname": "芡实糕"
            }
          ]
        },
        {
          "flag": "qp_commend",
          "pid": 26722862,
          "pname": "特产品类",
          "valueList": [
            {
              "count": 30,
              "flag": "qp_commend",
              "vid": 374892361,
              "vname": "厦门蛋黄酥"
            },
            {
              "count": 1,
              "flag": "qp_commend",
              "vid": 527560152,
              "vname": "厦门蜜麻花"
            },
            {
              "count": 5,
              "flag": "qp_commend",
              "vid": 201518861,
              "vname": "沈大成糕点"
            },
            {
              "count": 50,
              "flag": "qp_commend",
              "vid": 8073359,
              "vname": "黄山烧饼"
            },
            {
              "count": 39,
              "flag": "qp_commend",
              "vid": 15866776,
              "vname": "厦门馅饼"
            },
            {
              "count": 43,
              "flag": "qp_commend",
              "vid": 48569347,
              "vname": "稻香村糕点"
            },
            {
              "count": 24,
              "flag": "qp_commend",
              "vid": 201378108,
              "vname": "杭州桃酥"
            },
            {
              "count": 17,
              "flag": "qp_commend",
              "vid": 16128874,
              "vname": "茯苓夹饼"
            },
            {
              "count": 2,
              "flag": "qp_commend",
              "vid": 87763577,
              "vname": "临朐煎饼"
            },
            {
              "count": 6,
              "flag": "qp_commend",
              "vid": 378006523,
              "vname": "成都军屯锅盔"
            },
            {
              "count": 18,
              "flag": "qp_commend",
              "vid": 232550173,
              "vname": "天津糕点"
            },
            {
              "count": 1,
              "flag": "qp_commend",
              "vid": 591386648,
              "vname": "天津贵妃饼"
            },
            {
              "count": 3,
              "flag": "qp_commend",
              "vid": 9596956,
              "vname": "阜宁大糕"
            },
            {
              "count": 71,
              "flag": "qp_commend",
              "vid": 201384982,
              "vname": "西安甑糕"
            },
            {
              "count": 8,
              "flag": "qp_commend",
              "vid": 554954467,
              "vname": "万载百合糕"
            },
            {
              "count": 80,
              "flag": "qp_commend",
              "vid": 21396429,
              "vname": "新疆馕饼"
            },
            {
              "count": 11,
              "flag": "qp_commend",
              "vid": 8731802,
              "vname": "德辉酥饼"
            }
          ]
        },
        {
          "flag": "qp_commend",
          "pid": 31560,
          "pname": "口味",
          "valueList": [
            {
              "count": 339,
              "flag": "qp_commend",
              "vid": 94572,
              "vname": "原味"
            },
            {
              "count": 4,
              "flag": "qp_commend",
              "vid": 39450231,
              "vname": "酱香味"
            },
            {
              "count": 20,
              "flag": "qp_commend",
              "vid": 15267418,
              "vname": "芝麻味"
            },
            {
              "count": 5,
              "flag": "qp_commend",
              "vid": 19322341,
              "vname": "红豆味"
            },
            {
              "count": 11,
              "flag": "qp_commend",
              "vid": 15388760,
              "vname": "抹茶味"
            },
            {
              "count": 7,
              "flag": "qp_commend",
              "vid": 15301749,
              "vname": "综合口味"
            },
            {
              "count": 3,
              "flag": "qp_commend",
              "vid": 35488806,
              "vname": "紫薯味"
            },
            {
              "count": 22,
              "flag": "qp_commend",
              "vid": 6966386,
              "vname": "桂花味"
            },
            {
              "count": 55,
              "flag": "qp_commend",
              "vid": 4285520,
              "vname": "甜味"
            },
            {
              "count": 16,
              "flag": "qp_commend",
              "vid": 4134475,
              "vname": "玫瑰味"
            },
            {
              "count": 3,
              "flag": "qp_commend",
              "vid": 58499014,
              "vname": "蔓越梅味"
            },
            {
              "count": 3,
              "flag": "qp_commend",
              "vid": 20334606,
              "vname": "黑糖味"
            },
            {
              "count": 8,
              "flag": "qp_commend",
              "vid": 15328252,
              "vname": "花生味"
            },
            {
              "count": 9,
              "flag": "qp_commend",
              "vid": 3819599,
              "vname": "芒果味"
            },
            {
              "count": 43,
              "flag": "qp_commend",
              "vid": 4285523,
              "vname": "咸味"
            },
            {
              "count": 17,
              "flag": "qp_commend",
              "vid": 24779970,
              "vname": "咸香口味"
            },
            {
              "count": 7,
              "flag": "qp_commend",
              "vid": 6524487,
              "vname": "蓝莓味"
            },
            {
              "count": 0,
              "flag": "qp_commend",
              "vid": 14941010,
              "vname": "芋头味"
            },
            {
              "count": 5,
              "flag": "qp_commend",
              "vid": 15402006,
              "vname": "奶香味"
            },
            {
              "count": 4,
              "flag": "qp_commend",
              "vid": 18194246,
              "vname": "葱香味"
            }
          ]
        },
        {
          "flag": "qp_commend",
          "pid": 33488,
          "pname": "月饼馅种类",
          "valueList": [
            {
              "count": 0,
              "flag": "qp_commend",
              "vid": 119555,
              "vname": "蛋黄"
            },
            {
              "count": 0,
              "flag": "qp_commend",
              "vid": 15589575,
              "vname": "鲜肉"
            },
            {
              "count": 0,
              "flag": "qp_commend",
              "vid": 119554,
              "vname": "豆沙"
            },
            {
              "count": 0,
              "flag": "qp_commend",
              "vid": 7538510,
              "vname": "莲蓉"
            },
            {
              "count": 0,
              "flag": "qp_commend",
              "vid": 119553,
              "vname": "五仁"
            },
            {
              "count": 0,
              "flag": "qp_commend",
              "vid": 7383266,
              "vname": "多口味"
            },
            {
              "count": 0,
              "flag": "qp_commend",
              "vid": 28895,
              "vname": "玫瑰"
            },
            {
              "count": 0,
              "flag": "qp_commend",
              "vid": 54842685,
              "vname": "玫瑰豆沙"
            },
            {
              "count": 0,
              "flag": "qp_commend",
              "vid": 3436372,
              "vname": "肉松"
            },
            {
              "count": 0,
              "flag": "qp_commend",
              "vid": 6933414,
              "vname": "抹茶"
            },
            {
              "count": 0,
              "flag": "qp_commend",
              "vid": 15824491,
              "vname": "枣泥"
            },
            {
              "count": 0,
              "flag": "qp_commend",
              "vid": 84703,
              "vname": "桂花"
            },
            {
              "count": 0,
              "flag": "qp_commend",
              "vid": 27036358,
              "vname": "蛋黄莲蓉"
            },
            {
              "count": 0,
              "flag": "qp_commend",
              "vid": 3618077,
              "vname": "冰糖"
            },
            {
              "count": 0,
              "flag": "qp_commend",
              "vid": 4506726,
              "vname": "黑芝麻"
            },
            {
              "count": 0,
              "flag": "qp_commend",
              "vid": 41314,
              "vname": "火腿"
            },
            {
              "count": 0,
              "flag": "qp_commend",
              "vid": 7680530,
              "vname": "椒盐"
            },
            {
              "count": 0,
              "flag": "qp_commend",
              "vid": 16234625,
              "vname": "百果"
            }
          ]
        },
        {
          "flag": "qp_commend",
          "pid": 18877585,
          "pname": "套餐份量",
          "valueList": [
            {
              "count": 46,
              "flag": "qp_commend",
              "vid": 6070043,
              "vname": "3人份"
            },
            {
              "count": 51,
              "flag": "qp_commend",
              "vid": 44158624,
              "vname": "1人份"
            },
            {
              "count": 38,
              "flag": "qp_commend",
              "vid": 13397025,
              "vname": "2人份"
            },
            {
              "count": 10,
              "flag": "qp_commend",
              "vid": 13390043,
              "vname": "4人份"
            },
            {
              "count": 50,
              "flag": "qp_commend",
              "vid": 16775852,
              "vname": "5人份"
            }
          ]
        },
        {
          "flag": "qp_commend",
          "pid": 122562138,
          "pname": "市及以下",
          "valueList": [
            {
              "count": 16,
              "flag": "qp_commend",
              "vid": 3297377,
              "vname": "阿克苏地区"
            },
            {
              "count": 11,
              "flag": "qp_commend",
              "vid": 108380569,
              "vname": "千岛湖"
            },
            {
              "count": 0,
              "flag": "qp_commend",
              "vid": 117893521,
              "vname": "库车县"
            },
            {
              "count": 1,
              "flag": "qp_commend",
              "vid": 117889472,
              "vname": "屯溪区"
            },
            {
              "count": 14,
              "flag": "qp_commend",
              "vid": 3297379,
              "vname": "喀什地区"
            },
            {
              "count": 0,
              "flag": "qp_commend",
              "vid": 117892151,
              "vname": "D R7 5800U\u000e英特尔 酷睿 i5-7Y54\u000f英特尔 酷睿 i5-8300H\u000f英特尔 酷睿 i7-8650U\rAMD R9-6900HX\rAMD R"
            },
            {
              "count": 2,
              "flag": "qp_commend",
              "vid": 3297372,
              "vname": "吐鲁番地区"
            },
            {
              "count": 1,
              "flag": "qp_commend",
              "vid": 117888628,
              "vname": "潮阳区"
            },
            {
              "count": 0,
              "flag": "qp_commend",
              "vid": 117892403,
              "vname": "榆次区"
            },
            {
              "count": 9,
              "flag": "qp_commend",
              "vid": 117888629,
              "vname": "澄海区"
            }
          ]
        }
      ],
      "responseStatus": 0,
      "success": true,
      "traceList": []
    }
  },
  "message": null
}

<ApiExampleSection api="/api/taobao/search-item-list/v1" />

