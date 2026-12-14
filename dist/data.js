// Tri thức quan sát và các giả thuyết; đồng bộ sang Python qua knowledge/catalog.json.
export const propositions = [
  { id: 'A', title: 'Máy có nguồn điện', description: 'Đèn nguồn sáng hoặc có dấu hiệu nhận điện.', group: 'power', devices: ['laptop', 'desktop'], icon: 'power' },
  { id: 'B', title: 'Màn hình không hiển thị', description: 'Không thấy hình ảnh trên màn hình đang dùng sau khi bật máy.', group: 'display', devices: ['laptop', 'desktop'], icon: 'monitor' },
  { id: 'C', title: 'Màn hình ngoài hiển thị bình thường', description: 'Có hình ảnh khi kết nối với một màn hình khác.', group: 'display', devices: ['laptop', 'desktop'], icon: 'external' },
  { id: 'E', title: 'Hình ảnh thay đổi khi gập mở màn hình', description: 'Màn hình chớp, mất hình hoặc có hình ở một góc mở.', group: 'display', devices: ['laptop'], icon: 'laptop' },
  { id: 'G', title: 'Quạt tản nhiệt hoạt động', description: 'Nghe tiếng quạt hoặc cảm nhận luồng gió từ máy.', group: 'performance', devices: ['laptop', 'desktop'], icon: 'fan' },
  { id: 'H', title: 'Máy nóng bất thường', description: 'Vỏ máy nóng nhiều ngay cả khi chỉ dùng tác vụ nhẹ.', group: 'performance', devices: ['laptop', 'desktop'], icon: 'thermometer' },
  { id: 'I', title: 'Máy tự tắt trong khi sử dụng', description: 'Máy tắt đột ngột, không qua bước tắt hệ điều hành.', group: 'performance', devices: ['laptop', 'desktop'], icon: 'off' },
  { id: 'J', title: 'Không thể kết nối Wi-Fi', description: 'Không tìm thấy mạng hoặc kết nối mạng không thành công.', group: 'network', devices: ['laptop', 'desktop'], icon: 'wifi' },
  { id: 'K', title: 'Thiết bị khác vẫn truy cập mạng được', description: 'Điện thoại hoặc máy khác dùng cùng mạng bình thường.', group: 'network', devices: ['laptop', 'desktop'], icon: 'network' },
];

export const conclusions = [
  { id: 'D', title: 'Nghi ngờ lỗi ở cụm màn hình tích hợp' },
  { id: 'F', title: 'Nghi ngờ lỗi cáp hoặc đầu nối màn hình' },
  { id: 'L', title: 'Nghi ngờ hệ thống tản nhiệt gặp vấn đề' },
  { id: 'M', title: 'Nghi ngờ kết nối mạng trên thiết bị' },
];

export const initialRules = [
  { id: 'R1', conditions: ['A', 'B', 'C'], conclusion: 'D', name: 'Khoanh vùng cụm màn hình', group: 'display', active: true, kind: 'core' },
  { id: 'R2', conditions: ['D', 'E'], conclusion: 'F', name: 'Kiểm tra cáp và đầu nối', group: 'display', active: true, kind: 'core' },
  { id: 'R3', conditions: ['G', 'H', 'I'], conclusion: 'L', name: 'Khoanh vùng hệ thống tản nhiệt', group: 'performance', active: true, kind: 'core' },
  { id: 'R4', conditions: ['J', 'K'], conclusion: 'M', name: 'Khoanh vùng kết nối trên thiết bị', group: 'network', active: true, kind: 'core' },
];

export const categories = [
  { id: 'all', name: 'Tất cả' },
  { id: 'power', name: 'Nguồn điện' },
  { id: 'display', name: 'Màn hình' },
  { id: 'performance', name: 'Hiệu năng' },
  { id: 'network', name: 'Kết nối' },
];

export const sampleFacts = { A: true, B: true, C: true, E: true, G: true };
export const propositionById = (id) => [...propositions, ...conclusions].find((item) => item.id === id);

// Mỗi dòng gồm mã, phát biểu quan sát được, hướng dẫn ghi nhận.
const observationSets = {
  display: [
    ['DS1','Độ sáng đang ở mức rất thấp','Kiểm tra thanh độ sáng trong cài đặt hoặc phím chức năng.'],
    ['DS2','Cáp màn hình rời bị lỏng','Quan sát đầu cắm ở cả màn hình và máy tính, không tự tháo vỏ máy.'],
    ['DS3','Màn hình rời báo No signal','Ghi lại đúng thông báo hiển thị trên màn hình rời.'],
    ['DS4','Hình ảnh lỗi chỉ trong một ứng dụng','Các ứng dụng khác và màn hình desktop vẫn hiển thị bình thường.'],
    ['DS5','Desktop hiển thị bình thường','Lỗi không xuất hiện trên màn hình làm việc của hệ điều hành.'],
    ['DS6','Lỗi hình ảnh xuất hiện sau cập nhật','Ghi lại thời điểm cập nhật hệ điều hành hoặc trình điều khiển.'],
  ],
  power: [
    ['PW1','Ổ điện cấp nguồn cho thiết bị khác bình thường','Chỉ ghi nhận với thiết bị đã hoạt động an toàn trên ổ điện đó.'],
    ['PW2','Đèn trên bộ sạc không sáng','Chỉ quan sát nếu bộ sạc của bạn có đèn báo trạng thái.'],
    ['PW3','Dây hoặc đầu sạc có dấu hiệu hư hỏng','Có nứt, đứt, cháy sém hoặc biến dạng; dừng sử dụng bộ sạc đó.'],
    ['PW4','Máy hoàn toàn không có đèn báo','Sau khi nhấn nút nguồn không thấy bất kỳ đèn nào trên máy.'],
    ['PW5','Máy lên nguồn khi dùng bộ sạc tương thích khác','Chỉ ghi nhận nếu đã có phép thử với bộ sạc đúng chuẩn thiết bị.'],
    ['PW6','Máy chỉ hoạt động khi cắm sạc','Rút nguồn sạc trong sử dụng bình thường thì máy tắt hoặc không bật được.'],
    ['PW7','Có tiếng bíp hoặc đèn nháy theo chu kỳ','Ghi lại số lần, màu đèn và mã máy để tra hướng dẫn hãng.'],
  ],
  performance: [
    ['PF1','CPU sử dụng cao kéo dài','Quan sát Task Manager hoặc Activity Monitor khi máy đang chậm.'],
    ['PF2','Bộ nhớ gần đầy trong lúc máy chậm','Ghi lại mức RAM sử dụng và ứng dụng đang mở.'],
    ['PF3','Nhiều ứng dụng tự chạy khi đăng nhập','Xem danh sách ứng dụng khởi động, chưa cần tắt ngay.'],
    ['PF4','Khe thông gió đang bị che','Máy đặt trên chăn, nệm hoặc bề mặt che khe hút và thoát gió.'],
    ['PF5','Máy chậm ngay cả với tác vụ nhẹ','Ghi rõ tác vụ: mở thư mục, gõ văn bản hay chuyển cửa sổ.'],
    ['PF6','Một ứng dụng chiếm phần lớn tài nguyên','Tên ứng dụng và mức sử dụng nổi bật trong trình quản lý tác vụ.'],
    ['PF7','Hiệu năng cải thiện sau khi đóng bớt ứng dụng','Lưu công việc trước khi đóng ứng dụng và ghi nhận sự thay đổi.'],
  ],
  network: [
    ['NW1','Wi-Fi của máy đang tắt','Kiểm tra công tắc hoặc mục Wi-Fi trong cài đặt mạng.'],
    ['NW2','Chế độ máy bay đang bật','Kiểm tra biểu tượng và trạng thái chế độ máy bay của hệ điều hành.'],
    ['NW3','Các thiết bị cùng mạng đều mất Internet','Đối chiếu trên điện thoại hoặc thiết bị khác cùng mạng.'],
    ['NW4','Máy vẫn kết nối được một mạng khác','Ghi nhận khi chuyển sang mạng tin cậy khác đã biết mật khẩu.'],
    ['NW5','Wi-Fi hiển thị vạch sóng rất yếu','Quan sát tại vị trí thường ngồi và khi ở gần router hơn.'],
    ['NW6','Kết nối tốt hơn khi ở gần router','So sánh cùng một tác vụ tại hai vị trí.'],
    ['NW7','Máy kết nối Wi-Fi nhưng báo không có Internet','Ghi lại biểu tượng mạng và nguyên văn thông báo.'],
  ],
  battery: [
    ['BA1','Đã cắm sạc nhưng phần trăm pin không tăng','Ghi lại mức pin trước và sau một khoảng sử dụng phù hợp.'],
    ['BA2','Đang dùng bộ sạc đúng thông số của máy','Đối chiếu hướng dẫn hãng; không đoán thông số từ hình dáng đầu cắm.'],
    ['BA3','Pin dừng sạc tại ngưỡng giới hạn đã cấu hình','Cài đặt của hãng có bật giới hạn hoặc tối ưu sạc.'],
    ['BA4','Pin tụt nhanh với tác vụ nhẹ','So sánh trong điều kiện độ sáng và ứng dụng tương tự trước đây.'],
    ['BA5','Hệ điều hành báo cần bảo dưỡng pin','Ghi lại thông báo sức khỏe pin trong công cụ của hệ điều hành hoặc hãng.'],
    ['BA6','Thân máy hoặc khu vực pin bị phồng','Dừng sạc và sử dụng; không ấn ép hoặc tự tháo pin.'],
    ['BA7','Pin vẫn sạc khi dùng bộ sạc tương thích khác','Chỉ ghi nhận nếu đã thử với thiết bị đúng chuẩn.'],
    ['BA8','Có ứng dụng dùng nhiều năng lượng nền','Quan sát báo cáo sử dụng pin của hệ điều hành.'],
  ],
  audio: [
    ['AU1','Không nghe được âm thanh','Ghi rõ loa trong, tai nghe dây hay tai nghe Bluetooth đang dùng.'],
    ['AU2','Âm lượng hệ thống đang tắt hoặc bằng không','Kiểm tra nút mute và thanh âm lượng chung.'],
    ['AU3','Thiết bị phát âm thanh đang chọn không đúng','Ví dụ âm thanh đang chuyển sang màn hình HDMI thay vì loa.'],
    ['AU4','Tai nghe có tiếng nhưng loa trong không có','So sánh cùng một nội dung với hai thiết bị phát.'],
    ['AU5','Lỗi âm thanh chỉ xảy ra trong một ứng dụng','Các ứng dụng khác vẫn phát tiếng bình thường.'],
    ['AU6','Micro không thu được tiếng','Kiểm tra bằng công cụ thử micro của hệ điều hành hoặc ứng dụng.'],
    ['AU7','Ứng dụng chưa được cấp quyền micro','Xem quyền truy cập micro của đúng ứng dụng đang dùng.'],
    ['AU8','Micro vẫn hoạt động trong ứng dụng khác','So sánh bản ghi hoặc chỉ báo âm thanh ở một ứng dụng khác.'],
  ],
  keyboard: [
    ['KB1','Một số phím không nhận thao tác','Ghi lại phím nào và có lặp lại ở nhiều ứng dụng không.'],
    ['KB2','Bàn phím ngoài hoạt động bình thường','So sánh thao tác tương tự với bàn phím rời.'],
    ['KB3','Ký tự gõ ra khác ký hiệu trên phím','Ghi nhận ngôn ngữ và bố cục bàn phím đang chọn.'],
    ['KB4','Bố cục bàn phím đang chọn khác mong muốn','Ví dụ bố cục ngôn ngữ hoặc bộ gõ chưa đúng.'],
    ['KB5','Touchpad không phản hồi','Thử trong nhiều cửa sổ; không thay đổi cài đặt khi chưa ghi nhận.'],
    ['KB6','Touchpad đang bị tắt trong cài đặt','Kiểm tra công tắc touchpad hoặc phím chức năng tương ứng.'],
    ['KB7','Chuột USB vẫn điều khiển bình thường','Chuột ngoài hoạt động trong cùng phiên sử dụng.'],
    ['KB8','Chuột hoặc bàn phím không dây có pin yếu','Quan sát đèn báo pin hoặc trạng thái pin được hệ điều hành hiển thị.'],
  ],
  bluetooth: [
    ['BL1','Không ghép nối được thiết bị Bluetooth','Ghi lại tên thiết bị và thông báo lúc ghép nối.'],
    ['BL2','Bluetooth trên máy đang tắt','Kiểm tra công tắc Bluetooth trong cài đặt.'],
    ['BL3','Phụ kiện chưa vào chế độ ghép nối','Đối chiếu tín hiệu đèn hoặc hướng dẫn của phụ kiện.'],
    ['BL4','Phụ kiện đang kết nối với thiết bị khác','Ví dụ tai nghe vẫn nối với điện thoại hoặc máy khác.'],
    ['BL5','Phụ kiện vẫn ghép nối được với máy khác','So sánh với một thiết bị tin cậy đã biết hoạt động bình thường.'],
    ['BL6','Phụ kiện hết pin hoặc báo pin yếu','Quan sát trạng thái hoặc đèn báo của phụ kiện.'],
    ['BL7','Kết nối ổn định hơn khi đặt phụ kiện gần máy','So sánh ở khoảng cách gần và tránh vật cản.'],
  ],
  storage: [
    ['ST1','Ổ hệ thống báo gần hết dung lượng','Xem dung lượng trống trong cài đặt lưu trữ.'],
    ['ST2','Không lưu được tệp vì thiếu dung lượng','Ứng dụng báo rõ lý do không đủ không gian lưu trữ.'],
    ['ST3','Ổ USB không xuất hiện trong danh sách tệp','Quan sát trong trình quản lý tệp sau khi cắm ổ.'],
    ['ST4','Ổ USB vẫn hoạt động trên máy khác','Chỉ thử nếu thiết bị không có dấu hiệu hư hỏng vật lý.'],
    ['ST5','Ổ USB hoạt động ở cổng khác trên cùng máy','So sánh bằng cùng ổ và cùng cáp nếu có thể.'],
    ['ST6','Ổ đĩa báo lỗi đọc hoặc ghi','Ghi lại thông báo; ưu tiên bảo vệ dữ liệu đang có.'],
    ['ST7','Chưa có bản sao của dữ liệu quan trọng','Xác nhận nơi đang lưu bản sao gần nhất, nếu có.'],
  ],
  startup: [
    ['SU1','Máy dừng ở logo khởi động','Ghi nhận logo của hãng hay logo hệ điều hành.'],
    ['SU2','Hệ điều hành không vào được màn hình đăng nhập','Máy có nguồn nhưng chưa đến được nơi đăng nhập.'],
    ['SU3','Máy báo mã dừng hoặc màn hình lỗi','Ghi đúng mã lỗi, không chỉ màu nền màn hình.'],
    ['SU4','Sự cố bắt đầu sau khi cập nhật','Ghi thời điểm và loại cập nhật nếu biết.'],
    ['SU5','Có thiết bị USB gắn vào khi bật máy','Ghi lại các phụ kiện đang cắm trước khi thay đổi.'],
    ['SU6','Máy khởi động được sau khi tháo phụ kiện ngoài','Chỉ tháo thiết bị ngoại vi khi máy đã tắt theo hướng dẫn phù hợp.'],
    ['SU7','Máy yêu cầu khóa khôi phục BitLocker','Không gửi khóa khôi phục trong ghi chú hoặc chia sẻ cho người lạ.'],
  ],
  camera: [
    ['CA1','Ứng dụng không thấy camera','Ghi lại tên ứng dụng và thông báo lỗi.'],
    ['CA2','Nắp che camera đang đóng','Kiểm tra nắp che vật lý hoặc công tắc riêng tư của máy.'],
    ['CA3','Ứng dụng chưa được cấp quyền camera','Kiểm tra quyền camera cho đúng ứng dụng hoặc trang web.'],
    ['CA4','Camera hoạt động trong ứng dụng khác','Ví dụ xem được hình trong ứng dụng Camera nhưng không trong cuộc họp.'],
    ['CA5','Ứng dụng đang chọn sai camera','Tên camera được chọn không phải thiết bị bạn muốn dùng.'],
    ['CA6','Camera rời hoạt động ở cổng USB khác','So sánh cùng camera và cáp kết nối.'],
    ['CA7','Có ứng dụng khác đang sử dụng camera','Ghi lại ứng dụng đang mở trước khi đóng chúng.'],
  ],
  printer: [
    ['PR1','Lệnh in không ra bản giấy','Ghi nhận thông báo và trạng thái trong hàng đợi in.'],
    ['PR2','Máy in đang báo ngoại tuyến','Trạng thái Offline xuất hiện trong cài đặt hoặc ứng dụng.'],
    ['PR3','Máy tính và máy in đang dùng mạng khác nhau','Đối chiếu tên mạng trên hai thiết bị nếu dùng máy in Wi-Fi.'],
    ['PR4','Có lệnh in đang mắc trong hàng đợi','Một tác vụ cũ chưa hoàn thành hoặc đang báo lỗi.'],
    ['PR5','Máy in báo hết giấy hoặc kẹt giấy','Làm theo hướng dẫn của chính máy in, không kéo giấy cưỡng ép.'],
    ['PR6','Máy in hoạt động từ thiết bị khác','So sánh với cùng máy in ở thời điểm gần nhau.'],
    ['PR7','Ứng dụng đang chọn sai máy in đích','Kiểm tra tên máy in trong hộp thoại trước khi gửi lệnh.'],
  ],
};
for (const [group, rows] of Object.entries(observationSets)) {
  propositions.push(...rows.map(([id,title,description])=>({id,title,description,group,devices:group==='battery'||id==='KB5'||id==='KB6'?['laptop']:['laptop','desktop']})));
}
propositions.find(p=>p.id==='PW6').devices=['laptop'];

// Các kết luận là hướng kiểm tra, không khẳng định linh kiện đã hỏng.
const conclusionSets = {
 display:['Kiểm tra độ sáng màn hình','Kiểm tra cáp và nguồn tín hiệu màn hình rời','Kiểm tra thiết lập hiển thị trong ứng dụng','Kiểm tra cấu hình và trình điều khiển hình ảnh'],
 power:['Kiểm tra đường cấp điện và bộ sạc','Ngừng dùng bộ sạc có dấu hiệu hư hỏng','Đối chiếu pin với nguồn điện ngoài','Tra mã đèn hoặc tiếng bíp theo hãng'],
 performance:['Kiểm tra tác vụ chiếm tài nguyên CPU','Kiểm tra áp lực bộ nhớ và ứng dụng nền','Cải thiện điều kiện thông gió','Xem lại ứng dụng tự khởi động'],
 network:['Kiểm tra công tắc Wi-Fi và chế độ máy bay','Kiểm tra router hoặc kết nối Internet chung','Kiểm tra phạm vi phủ sóng Wi-Fi','Đối chiếu cấu hình mạng trên thiết bị'],
 battery:['Đối chiếu bộ sạc và khả năng nhận sạc','Kiểm tra giới hạn hoặc tối ưu sạc','Kiểm tra sức khỏe pin và mức dùng năng lượng','Ngừng sạc và nhờ kiểm tra pin bị phồng'],
 audio:['Kiểm tra âm lượng và thiết bị phát','Kiểm tra âm thanh riêng của ứng dụng','Đối chiếu đường phát loa trong và tai nghe','Kiểm tra quyền và thiết bị thu micro'],
 keyboard:['Đối chiếu bàn phím tích hợp với bàn phím rời','Kiểm tra bố cục bàn phím và bộ gõ','Kiểm tra công tắc touchpad','Kiểm tra pin và kết nối thiết bị nhập'],
 bluetooth:['Kiểm tra công tắc Bluetooth','Kiểm tra trạng thái ghép nối phụ kiện','Kiểm tra pin và khoảng cách phụ kiện','Đối chiếu ghép nối trên máy tính'],
 storage:['Giải phóng dung lượng sau khi xem lại tệp','Đối chiếu cổng và kết nối ổ USB','Ưu tiên sao lưu trước khi xử lý lỗi lưu trữ','Nhờ hỗ trợ khi lỗi đọc ghi tiếp tục'],
 startup:['Ghi nhận mã lỗi và thời điểm khởi động','Đối chiếu phụ kiện trong quá trình bật máy','Chuẩn bị phương án khôi phục phù hợp','Tìm khóa BitLocker trong tài khoản của chủ máy'],
 camera:['Kiểm tra nắp che và camera được chọn','Kiểm tra quyền camera của ứng dụng','Đối chiếu ứng dụng đang chiếm camera','Đối chiếu cổng kết nối camera rời'],
 printer:['Kiểm tra máy in đích và hàng đợi','Kiểm tra kết nối hoặc trạng thái ngoại tuyến','Kiểm tra giấy và thông báo trên máy in','Đối chiếu cấu hình in trên máy tính'],
};
const prefixes={display:'DS',power:'PW',performance:'PF',network:'NW',battery:'BA',audio:'AU',keyboard:'KB',bluetooth:'BL',storage:'ST',startup:'SU',camera:'CA',printer:'PR'};
for(const [group,titles] of Object.entries(conclusionSets))titles.forEach((title,i)=>conclusions.push({id:`Q_${prefixes[group]}${i+1}`,title,group}));
const ruleSets = {
 display:[[['B','DS1'],1], [['DS2','DS3'],2], [['DS4','DS5'],3], [['A','DS6'],4], [['Q_DS2','DS6'],4]],
 power:[[['PW1','PW2','PW4'],1], [['PW3'],2], [['PW6','A'],3], [['PW7'],4], [['PW1','PW5'],1]],
 performance:[[['PF1','PF6'],1], [['PF2','PF7'],2], [['H','PF4'],3], [['PF3','PF5'],4], [['Q_PF2','PF3'],4]],
 network:[[['J','NW1'],1], [['NW3','NW7'],2], [['NW5','NW6'],3], [['J','K','NW4'],4], [['J','NW2'],1]],
 battery:[[['BA1','BA2','BA7'],1], [['BA1','BA3'],2], [['BA4','BA5'],3], [['BA6'],4], [['BA4','BA8'],3]],
 audio:[[['AU1','AU2'],1], [['AU1','AU5'],2], [['AU1','AU4'],3], [['AU6','AU7'],4], [['AU1','AU3'],1]],
 keyboard:[[['KB1','KB2'],1], [['KB3','KB4'],2], [['KB5','KB6'],3], [['KB8'],4], [['KB5','KB7'],3]],
 bluetooth:[[['BL1','BL2'],1], [['BL1','BL3'],2], [['BL6','BL7'],3], [['BL1','BL5'],4], [['BL1','BL4'],2]],
 storage:[[['ST1','ST2'],1], [['ST3','ST5'],2], [['ST6','ST7'],3], [['ST6'],4], [['ST3','ST4'],2]],
 startup:[[['SU1','SU3'],1], [['SU5','SU6'],2], [['SU2','SU4'],3], [['SU7'],4], [['SU2','SU3'],1]],
 camera:[[['CA1','CA2'],1], [['CA1','CA3'],2], [['CA1','CA4','CA7'],3], [['CA1','CA6'],4], [['CA1','CA5'],1]],
 printer:[[['PR1','PR7'],1], [['PR2','PR3'],2], [['PR1','PR5'],3], [['PR1','PR6'],4], [['PR1','PR4'],1]],
};
// Luật bổ sung độ phủ: mỗi câu hỏi của một nhóm phải được ít nhất một luật của chính nhóm đó sử dụng.
// Đặt sau cùng để giữ nguyên mã R1–R64 đã có.
const coverageRules = [
 ['power',['I','PW6'],3],
 ['battery',['PW6','BA5'],3],
 ['startup',['SU1','PW7'],1],
 ['audio',['AU6','AU8'],4],
];
const pushRule=(group,conditions,index)=>{
 const conclusion=`Q_${prefixes[group]}${index}`;
 initialRules.push({id:`R${initialRules.length+1}`,conditions,conclusion,name:conclusions.find(c=>c.id===conclusion).title,group,active:true,kind:'check-direction'});
};
for(const [group,rows] of Object.entries(ruleSets))for(const [conditions,index] of rows)pushRule(group,conditions,index);
for(const [group,conditions,index] of coverageRules)pushRule(group,conditions,index);
initialRules.forEach(rule=>{rule.seedKey=`catalog-4:${rule.id}`;});
Object.assign(conclusions.find(c=>c.id==='D'),{group:'display'});
Object.assign(conclusions.find(c=>c.id==='F'),{group:'display'});
Object.assign(conclusions.find(c=>c.id==='L'),{group:'performance'});
Object.assign(conclusions.find(c=>c.id==='M'),{group:'network'});

// Kết luận chỉ có nghĩa trên laptop (màn hình tích hợp, pin, touchpad). Máy để bàn không được chọn các mục tiêu này.
const laptopOnlyConclusions=['D','F','Q_PW3','Q_KB3'];
for(const c of conclusions)c.devices=laptopOnlyConclusions.includes(c.id)?['laptop']:['laptop','desktop'];

// Cặp dấu hiệu trái nghĩa: cùng trả lời "Có" thì hệ thống cảnh báo người dùng xem lại (không chặn phân tích).
export const exclusions = [
 ['A','PW4','Máy có nguồn điện nhưng lại hoàn toàn không có đèn báo.'],
 ['B','DS5','Màn hình không hiển thị nhưng desktop lại hiển thị bình thường.'],
 ['NW1','NW7','Wi-Fi đang tắt nhưng máy lại đang kết nối Wi-Fi.'],
 ['CA2','CA4','Nắp che camera đang đóng nhưng camera vẫn có hình ở ứng dụng khác.'],
];
