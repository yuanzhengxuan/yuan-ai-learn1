export default defineAppConfig({
  pages: [
    'pages/index/index',
    'pages/generating/index',
    'pages/quiz/index',
    'pages/report/index',
    'pages/mine/index',
    'pages/records/index',
    'pages/analysis/index',
    'pages/wrongbook/index',
    'pages/wrong-detail/index',
    'pages/share/index'
  ],
  tabBar: {
    color: '#8A8376',
    selectedColor: '#23211D',
    backgroundColor: '#FFFFFF',
    borderStyle: 'black',
    list: [
      {
        pagePath: 'pages/index/index',
        text: '闯关',
        iconPath: 'assets/tab/flag.png',
        selectedIconPath: 'assets/tab/flag-on.png'
      },
      {
        pagePath: 'pages/mine/index',
        text: '我的',
        iconPath: 'assets/tab/user.png',
        selectedIconPath: 'assets/tab/user-on.png'
      }
    ]
  },
  window: {
    backgroundTextStyle: 'dark',
    backgroundColor: '#FFF8E7',
    navigationBarBackgroundColor: '#FFF8E7',
    navigationBarTitleText: 'AI 知识闯关',
    navigationBarTextStyle: 'black'
  }
})
